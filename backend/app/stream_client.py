"""Where events come from: the live Wikimedia stream, or a recording of it."""

import asyncio
import logging
import random
import time
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

import httpx

from app.events import SkipEvent, parse_event

STREAM_URL = "https://stream.wikimedia.org/v2/stream/recentchange"

CONNECT_TIMEOUT = 10  # seconds
SILENCE_TIMEOUT = 30  # the stream is never quiet this long, so the connection must be dead
MAX_RETRY_DELAY = 60

logger = logging.getLogger(__name__)

Sleep = Callable[[float], Awaitable[None]]


class EventSource(ABC):
    """Somewhere raw event lines come from. The rest of the app does not care which one."""

    mode: str
    speed: float = 1.0
    connected: bool = False

    @abstractmethod
    def lines(self) -> AsyncIterator[str]:
        """Yield raw JSON lines as they arrive."""


class ReplaySource(EventSource):
    """Plays a recorded file once, with the same gaps between edits as the recording."""

    mode = "replay"

    def __init__(
        self,
        path: Path,
        speed: float = 1.0,
        sleep: Sleep = asyncio.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ):
        self._path = path
        self.speed = speed
        self._sleep = sleep  # tests pass in fakes, so they do not have to wait
        self._monotonic = monotonic

    async def lines(self) -> AsyncIterator[str]:
        started = self._monotonic()
        first = latest = None  # times of the first edit, and of the newest so far
        self.connected = True
        try:
            with self._path.open(encoding="utf-8") as file:
                for line in file:
                    timestamp = self._edit_time(line)
                    if first is None:
                        first = latest = timestamp
                    elif timestamp is not None and timestamp > latest:
                        latest = timestamp
                        # Work from the start time, so small delays do not add up.
                        due = started + (latest - first) / self.speed
                        await self._sleep(max(0, due - self._monotonic()))
                    yield line
        finally:
            self.connected = False

    @staticmethod
    def _edit_time(line: str) -> float | None:
        """When the edit happened, or None for lines that are not usable edits."""
        try:
            return parse_event(line).timestamp
        except SkipEvent:
            return None


@dataclass(frozen=True)
class SseMessage:
    data: str
    id: str | None


class SseParser:
    """Turns the bytes of a Server-Sent Events stream into complete messages.

    A message is some "name: value" lines followed by a blank line. Network chunks
    can end anywhere, even inside a character, so unfinished lines wait in a buffer.
    """

    def __init__(self):
        self._buffer = b""
        self._data: list[str] = []
        self._id: str | None = None

    def feed(self, chunk: bytes) -> list[SseMessage]:
        *lines, self._buffer = (self._buffer + chunk).split(b"\n")
        messages = []
        for line in lines:
            message = self._read_line(line.rstrip(b"\r").decode("utf-8", errors="replace"))
            if message is not None:
                messages.append(message)
        return messages

    def _read_line(self, line: str) -> SseMessage | None:
        if line == "":
            return self._finish_message()
        name, _, value = line.partition(":")  # a comment has an empty name, so it is ignored
        value = value.removeprefix(" ")
        if name == "data":
            self._data.append(value)
        elif name == "id":
            self._id = value
        return None

    def _finish_message(self) -> SseMessage | None:
        if not self._data:
            return None
        message = SseMessage(data="\n".join(self._data), id=self._id)
        self._data = []
        return message


class LiveSource(EventSource):
    """Reads Wikimedia's live stream, and reconnects whenever the connection is lost."""

    mode = "live"

    def __init__(
        self,
        contact: str,
        sleep: Sleep = asyncio.sleep,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        # Wikimedia refuses clients that do not say how to contact their owner.
        self._headers = {
            "User-Agent": f"WikiPulse/0.1 ({contact})",
            "Accept": "text/event-stream",
        }
        self._sleep = sleep
        self._transport = transport  # tests pass in a fake server
        self._last_event_id: str | None = None

    async def lines(self) -> AsyncIterator[str]:
        failures = 0
        timeout = httpx.Timeout(CONNECT_TIMEOUT, read=SILENCE_TIMEOUT)
        async with httpx.AsyncClient(
            headers=self._headers, timeout=timeout, transport=self._transport
        ) as client:
            while True:
                try:
                    async for data in self._read_connection(client):
                        failures = 0
                        yield data
                    reason = "closed by the server"
                except httpx.HTTPError as error:
                    reason = f"{type(error).__name__}: {error}"
                delay = self._retry_delay(failures)
                logger.warning("Stream lost (%s). Retrying in %.1f s", reason, delay)
                await self._sleep(delay)
                failures += 1

    async def _read_connection(self, client: httpx.AsyncClient) -> AsyncIterator[str]:
        """Yield events from one connection until it ends or fails."""
        # Ask Wikimedia to continue from the last event we received.
        headers = {"Last-Event-ID": self._last_event_id} if self._last_event_id else {}
        async with client.stream("GET", STREAM_URL, headers=headers) as response:
            response.raise_for_status()
            parser = SseParser()
            self.connected = True
            try:
                async for chunk in response.aiter_bytes():
                    for message in parser.feed(chunk):
                        self._last_event_id = message.id or self._last_event_id
                        yield message.data
            finally:
                self.connected = False

    @staticmethod
    def _retry_delay(failures: int) -> float:
        """Double the wait each time, with randomness so many clients do not retry together."""
        return min(2**failures, MAX_RETRY_DELAY) * random.uniform(0.5, 1)

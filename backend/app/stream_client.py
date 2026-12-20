"""WikiPulse starter: reads the Wikimedia recent-change stream and forwards edits to browsers.

Run:
    cd backend
    uvicorn app.stream_client:app --reload
"""

import asyncio
import json
import logging
import random
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.config import Settings
from app.events import SkipEvent, parse_event

STREAM_URL = "https://stream.wikimedia.org/v2/stream/recentchange"

CONNECT_TIMEOUT = 10  # seconds
SILENCE_TIMEOUT = 30  # the stream is never quiet this long, so the connection must be dead
MAX_RETRY_DELAY = 60

logger = logging.getLogger(__name__)

Sleep = Callable[[float], Awaitable[None]]

class EventSource(ABC):
    """Somewhere raw event lines come from. The rest of the app does not care which one."""

    @abstractmethod
    def lines(self) -> AsyncIterator[str]:
        """Yield raw JSON lines as they arrive."""


class ReplaySource(EventSource):
    """Plays a recorded file once, with the same gaps between edits as the recording."""

    def __init__(
        self,
        path: Path,
        speed: float = 1.0,
        sleep: Sleep = asyncio.sleep,
    ):
        self._path = path
        self._speed = speed
        self._sleep = sleep  # tests pass in a fake, so they do not have to wait

    async def lines(self) -> AsyncIterator[str]:
        latest = None  # time of the newest edit played so far
        with self._path.open(encoding="utf-8") as file:
            for line in file:
                timestamp = self._edit_time(line)
                if timestamp is not None:
                    if latest is not None and timestamp > latest:
                        await self._sleep((timestamp - latest) / self._speed)
                    latest = timestamp if latest is None else max(latest, timestamp)
                yield line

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
            async for chunk in response.aiter_bytes():
                for message in parser.feed(chunk):
                    self._last_event_id = message.id or self._last_event_id
                    yield message.data

    @staticmethod
    def _retry_delay(failures: int) -> float:
        """Double the wait each time, with randomness so many clients do not retry together."""
        return min(2**failures, MAX_RETRY_DELAY) * random.uniform(0.5, 1)


app = FastAPI()
clients: set[WebSocket] = set()


async def read_stream():
    source = LiveSource(contact=Settings.from_env().contact)
    async for line in source.lines():
        try:
            event = json.loads(line)
            for ws in list(clients):
                await ws.send_json(event)
        except:
            pass


@app.on_event("startup")
async def start_reader():
    asyncio.create_task(read_stream())


@app.get("/health")
async def health():
    return {"status": "ok", "clients": len(clients)}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clients.discard(ws)

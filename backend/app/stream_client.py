"""WikiPulse starter: reads the Wikimedia recent-change stream and forwards edits to browsers.

Run:
    pip install fastapi uvicorn requests
    uvicorn stream_client:app --reload
"""

import asyncio
import json
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import requests
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.events import SkipEvent, parse_event

STREAM_URL = "https://stream.wikimedia.org/v2/stream/recentchange"
HEADERS = {"User-Agent": "WikiPulse/0.1 (take-home starter)"}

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
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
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


app = FastAPI()
clients: set[WebSocket] = set()


async def read_stream():
    response = requests.get(STREAM_URL, headers=HEADERS, stream=True)
    for line in response.iter_lines():
        if not line.startswith(b"data:"):
            continue
        try:
            event = json.loads(line[5:])
            for ws in list(clients):
                await ws.send_json(event)
        except:
            pass
        await asyncio.sleep(0)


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

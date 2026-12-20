"""The web app. Run it from the backend folder:

    uvicorn app.main:app --timeout-graceful-shutdown 3

Without the time limit, one stuck browser can stop the server from shutting down.
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, WebSocket, WebSocketDisconnect

from app.ai import AiProvider, CallLimiter, FakeProvider, GeminiProvider
from app.broadcast import Broadcaster, Subscriber
from app.clock import StreamClock
from app.config import SAMPLE_FILE, Settings
from app.pipeline import Pipeline
from app.review import FlagReviewer
from app.stats import RollingStats
from app.stream_client import EventSource, LiveSource, ReplaySource
from app.summary import FAKE_SUMMARY, Summarizer
from app.vandalism import VandalismDetector

logger = logging.getLogger(__name__)


def create_source(settings: Settings) -> EventSource:
    if settings.stream_mode == "replay":
        return ReplaySource(SAMPLE_FILE, settings.replay_speed)
    return LiveSource(settings.contact)


def create_ai(settings: Settings) -> AiProvider:
    if not settings.gemini_api_key:
        return FakeProvider([FAKE_SUMMARY])
    limiter = CallLimiter(settings.ai_calls_per_minute, settings.ai_calls_per_day)
    return GeminiProvider(settings.gemini_api_key, settings.gemini_model, limiter)


def create_app(source: EventSource, ai: AiProvider) -> FastAPI:
    broadcaster = Broadcaster()
    stats = RollingStats()
    clock = StreamClock(source.speed)
    summarizer = Summarizer(ai, stats, clock, broadcaster)
    reviewer = FlagReviewer(ai, VandalismDetector(), broadcaster)
    pipeline = Pipeline(source, stats, clock, broadcaster, summarizer, reviewer)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # Keep the tasks, so they can be stopped when the app shuts down. They are separate,
        # so a slow or failing AI never holds up the stream.
        tasks = [
            asyncio.create_task(part.run()) for part in (pipeline, summarizer, reviewer)
        ]
        yield
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    app = FastAPI(title="WikiPulse", lifespan=lifespan)

    @app.get("/health")
    async def health(response: Response) -> dict:
        report = pipeline.health()
        if report["status"] == "stopped":
            response.status_code = 503  # tells monitoring tools to restart the app
        return {**report, "clients": len(broadcaster)}

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        await ws.accept()
        subscriber = broadcaster.connect(first_message=pipeline.snapshot())
        try:
            await serve_browser(ws, subscriber)
        finally:
            broadcaster.disconnect(subscriber)

    return app


async def serve_browser(ws: WebSocket, subscriber: Subscriber) -> None:
    """Send messages until the browser leaves or falls too far behind."""
    tasks = [
        asyncio.create_task(send_messages(ws, subscriber)),
        asyncio.create_task(wait_until_closed(ws)),
        # Separate, because a stuck browser can leave send_messages waiting forever.
        asyncio.create_task(subscriber.too_slow.wait()),
    ]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        # Not gather(): if we are cancelled here, it hides who cancelled us.
        await asyncio.wait(tasks)
    for task in tasks:
        error = None if task.cancelled() else task.exception()
        if error is not None and not isinstance(error, WebSocketDisconnect):
            logger.error("Browser connection failed", exc_info=error)


async def send_messages(ws: WebSocket, subscriber: Subscriber) -> None:
    while True:
        await ws.send_text(await subscriber.next_message())


async def wait_until_closed(ws: WebSocket) -> None:
    # Browsers have nothing to tell us yet, so ignore anything they send.
    while (await ws.receive())["type"] != "websocket.disconnect":
        pass


settings = Settings.from_env()
app = create_app(create_source(settings), create_ai(settings))

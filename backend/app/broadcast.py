"""Sends messages to every connected browser without letting one hold up the others."""

import asyncio
import json
import logging

MAX_QUEUED_MESSAGES = 100  # about 20 seconds of updates

logger = logging.getLogger(__name__)


class Subscriber:
    """One browser's queue of messages waiting to be sent."""

    def __init__(self, max_queued: int):
        self._queue: asyncio.Queue[str] = asyncio.Queue(max_queued)
        self.too_slow = asyncio.Event()

    def add(self, text: str) -> None:
        """Queue a message without waiting. A full queue means the browser is too slow."""
        try:
            self._queue.put_nowait(text)
        except asyncio.QueueFull:
            self.too_slow.set()

    async def next_message(self) -> str:
        return await self._queue.get()


class Broadcaster:
    def __init__(self, max_queued: int = MAX_QUEUED_MESSAGES):
        self._max_queued = max_queued
        self._subscribers: set[Subscriber] = set()

    def __len__(self) -> int:
        return len(self._subscribers)

    def connect(self, first_message: dict) -> Subscriber:
        subscriber = Subscriber(self._max_queued)
        subscriber.add(json.dumps(first_message))
        self._subscribers.add(subscriber)
        return subscriber

    def disconnect(self, subscriber: Subscriber) -> None:
        self._subscribers.discard(subscriber)

    def send(self, message: dict) -> None:
        text = json.dumps(message)  # once, not once per browser
        for subscriber in list(self._subscribers):
            subscriber.add(text)
            if subscriber.too_slow.is_set():
                logger.warning("Dropping a browser that fell too far behind")
                self.disconnect(subscriber)

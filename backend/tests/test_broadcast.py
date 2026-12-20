import asyncio
import json

from app.broadcast import Broadcaster


def read(subscriber) -> dict:
    """Read the next message. Fails instead of waiting if there is none."""

    async def next_message() -> str:
        async with asyncio.timeout(1):
            return await subscriber.next_message()

    return json.loads(asyncio.run(next_message()))


def test_first_message_comes_before_updates():
    broadcaster = Broadcaster()
    subscriber = broadcaster.connect({"n": 0})
    broadcaster.send({"n": 1})
    assert [read(subscriber), read(subscriber)] == [{"n": 0}, {"n": 1}]


def test_everyone_gets_each_message():
    broadcaster = Broadcaster()
    subscribers = [broadcaster.connect({"n": 0}) for _ in range(2)]
    broadcaster.send({"n": 1})
    for subscriber in subscribers:
        read(subscriber)
        assert read(subscriber) == {"n": 1}


def test_slow_browser_is_dropped_and_others_are_not_affected():
    broadcaster = Broadcaster(max_queued=2)
    slow = broadcaster.connect({"n": 0})
    fast = broadcaster.connect({"n": 0})
    received = [read(fast)]
    for n in range(1, 5):
        broadcaster.send({"n": n})
        received.append(read(fast))

    assert slow.too_slow.is_set()
    assert not fast.too_slow.is_set()
    assert len(broadcaster) == 1
    assert received == [{"n": n} for n in range(5)]


def test_disconnecting_twice_is_harmless():
    broadcaster = Broadcaster()
    subscriber = broadcaster.connect({"n": 0})
    broadcaster.disconnect(subscriber)
    broadcaster.disconnect(subscriber)
    assert len(broadcaster) == 0

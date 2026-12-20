import asyncio
import json

from fastapi.testclient import TestClient

from app.ai import FakeProvider, GeminiProvider
from app.config import Settings
from app.main import create_ai, create_app, create_source
from app.stream_client import EventSource, LiveSource, ReplaySource


class OneEditSource(EventSource):
    """Sends one edit, then stays connected until the app stops it."""

    mode = "live"

    def __init__(self):
        self.stopped = False

    async def lines(self):
        self.connected = True
        try:
            yield json.dumps(
                {"id": 1, "type": "edit", "wiki": "enwiki", "title": "Mars", "timestamp": 1000}
            )
            await asyncio.Event().wait()
        finally:
            self.stopped = True


class CrashingSource(EventSource):
    """Stands in for a bug in our own code."""

    mode = "live"

    async def lines(self):
        self.connected = True
        yield ""
        raise RuntimeError("bug")


def receive_until(ws, wanted) -> dict:
    """Read messages until one matches. There are only a few types, so this ends quickly."""
    for _ in range(20):
        message = ws.receive_json()
        if wanted(message):
            return message
    raise AssertionError("the expected message never came")


def test_settings_choose_the_source():
    assert isinstance(create_source(Settings(stream_mode="live")), LiveSource)
    replay = create_source(Settings(stream_mode="replay", replay_speed=5))
    assert isinstance(replay, ReplaySource)
    assert replay.speed == 5


def test_ai_is_fake_without_a_key():
    assert isinstance(create_ai(Settings()), FakeProvider)
    assert isinstance(create_ai(Settings(gemini_api_key="test")), GeminiProvider)


def test_browser_gets_a_snapshot_then_updates():
    with TestClient(create_app(OneEditSource(), FakeProvider([]))) as client:
        with client.websocket_connect("/ws") as ws:
            assert ws.receive_json()["type"] == "snapshot"
            stats = receive_until(
                ws, lambda m: m["type"] == "stats" and m["edits_per_minute"] == 1
            )
            assert stats["top_pages"] == [{"wiki": "enwiki", "title": "Mars", "edits": 1}]


def test_browser_is_forgotten_when_it_leaves():
    with TestClient(create_app(OneEditSource(), FakeProvider([]))) as client:
        with client.websocket_connect("/ws"):
            assert client.get("/health").json()["clients"] == 1
        for _ in range(50):
            if client.get("/health").json()["clients"] == 0:
                return
        raise AssertionError("the browser was never removed")


def test_shutdown_stops_the_source():
    source = OneEditSource()
    with TestClient(create_app(source, FakeProvider([]))):
        pass
    assert source.stopped


def test_a_crash_is_reported_to_health_and_to_browsers():
    with TestClient(create_app(CrashingSource(), FakeProvider([]))) as client:
        for _ in range(50):
            response = client.get("/health")
            if response.status_code == 503:
                break
        assert response.json()["status"] == "stopped"
        with client.websocket_connect("/ws") as ws:
            assert ws.receive_json()["status"]["connected"] is False

import asyncio
import json

import httpx
import pytest

from app.config import SAMPLE_FILE
from app.stream_client import LiveSource, ReplaySource, SseMessage, SseParser


def make_line(id: int, timestamp: float) -> str:
    return json.dumps(
        {"id": id, "type": "edit", "wiki": "enwiki", "title": "Mars", "timestamp": timestamp}
    )


def play(path, speed=1.0) -> tuple[list[str], list[float]]:
    """Play a file without waiting. Returns the lines and the waits it asked for."""
    waits = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)

    def fake_monotonic() -> float:
        return sum(waits)  # time only passes by sleeping

    async def collect() -> list[str]:
        source = ReplaySource(path, speed, sleep=fake_sleep, monotonic=fake_monotonic)
        return [line.rstrip("\n") async for line in source.lines()]

    return asyncio.run(collect()), waits


def test_lines_are_played_in_order_with_the_recorded_gaps(tmp_path):
    lines = [make_line(1, 100), make_line(2, 103), make_line(3, 104)]
    path = tmp_path / "events.jsonl"
    path.write_text("\n".join(lines), encoding="utf-8")

    assert play(path) == (lines, [3, 1])


def test_speed_shortens_the_gaps(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_text(make_line(1, 100) + "\n" + make_line(2, 110), encoding="utf-8")

    _, waits = play(path, speed=5)
    assert waits == [2]


def test_late_and_broken_lines_are_played_without_waiting(tmp_path):
    lines = [make_line(1, 100), "not json", make_line(2, 50), make_line(3, 101)]
    path = tmp_path / "events.jsonl"
    path.write_text("\n".join(lines), encoding="utf-8")

    # Only one wait: from 100 to 101. The late edit must not move the time back.
    assert play(path) == (lines, [1])


def test_whole_sample_file():
    lines, waits = play(SAMPLE_FILE)
    assert len(lines) == 2000
    assert sum(waits) == 719  # just under 12 minutes


# --- SseParser ---


def test_parser_reads_id_and_data_and_ignores_the_rest():
    chunk = b":ok\n\nevent: message\nid: 7\ndata: hello\n\n"
    assert SseParser().feed(chunk) == [SseMessage(data="hello", id="7")]


def test_parser_joins_several_data_lines():
    assert SseParser().feed(b"data: a\ndata: b\n\n") == [SseMessage(data="a\nb", id=None)]


def test_parser_accepts_windows_line_endings():
    assert SseParser().feed(b"data: a\r\n\r\n") == [SseMessage(data="a", id=None)]


def test_parser_handles_chunks_that_end_anywhere():
    parser = SseParser()
    messages = []
    for byte in "id: 1\ndata: café\n\n".encode():  # splits the two bytes of "é"
        messages += parser.feed(bytes([byte]))
    assert messages == [SseMessage(data="café", id="1")]


def test_parser_does_not_return_an_unfinished_message():
    assert SseParser().feed(b"data: half\n") == []


# --- LiveSource ---


class FakeWikimedia:
    """Gives one prepared reply per connection, and remembers what it was asked."""

    def __init__(self, *replies):
        self._replies = list(replies)
        self.requests: list[httpx.Request] = []
        self.waits: list[float] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)

    def read(self, count: int) -> list[str]:
        """Read this many events through a LiveSource."""

        async def collect() -> list[str]:
            source = LiveSource(
                "me@example.org", sleep=self.sleep, transport=httpx.MockTransport(self.handle)
            )
            lines = source.lines()
            return [await anext(lines) for _ in range(count)]

        return asyncio.run(collect())


def ok(body: bytes) -> httpx.Response:
    return httpx.Response(200, content=body)


def test_live_source_sends_the_contact():
    server = FakeWikimedia(ok(b"data: a\n\n"))
    assert server.read(1) == ["a"]
    assert "me@example.org" in server.requests[0].headers["User-Agent"]


def test_live_source_continues_after_the_last_event_when_the_connection_closes():
    server = FakeWikimedia(ok(b"id: 1\ndata: a\n\n"), ok(b"id: 2\ndata: b\n\n"))
    assert server.read(2) == ["a", "b"]
    assert "Last-Event-ID" not in server.requests[0].headers
    assert server.requests[1].headers["Last-Event-ID"] == "1"


@pytest.mark.parametrize(
    "problem",
    [
        httpx.Response(403),
        httpx.Response(500),
        httpx.ConnectError("no network"),
        httpx.ReadTimeout("silence"),
    ],
)
def test_live_source_recovers_from_problems(problem):
    server = FakeWikimedia(problem, ok(b"data: a\n\n"))
    assert server.read(1) == ["a"]
    assert len(server.waits) == 1


def test_waits_get_longer_up_to_a_limit_and_reset_after_success():
    problems = [httpx.Response(503) for _ in range(8)]
    server = FakeWikimedia(*problems, ok(b"data: a\n\n"), ok(b"data: b\n\n"))
    assert server.read(2) == ["a", "b"]
    limits = [1, 2, 4, 8, 16, 32, 60, 60, 1]  # the last one follows a success
    assert len(server.waits) == len(limits)
    for wait, limit in zip(server.waits, limits):
        assert limit / 2 <= wait <= limit

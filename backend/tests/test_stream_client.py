import asyncio
import json

from app.config import SAMPLE_FILE
from app.stream_client import ReplaySource


def make_line(id: int, timestamp: float) -> str:
    return json.dumps(
        {"id": id, "type": "edit", "wiki": "enwiki", "title": "Mars", "timestamp": timestamp}
    )


def play(path, speed=1.0) -> tuple[list[str], list[float]]:
    """Play a file without waiting. Returns the lines and the waits it asked for."""
    waits = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)

    async def collect() -> list[str]:
        source = ReplaySource(path, speed, sleep=fake_sleep)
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

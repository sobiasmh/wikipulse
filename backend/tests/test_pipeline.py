import json

from app.ai import FakeProvider
from app.clock import StreamClock
from app.pipeline import Pipeline
from app.review import FlagReviewer
from app.stats import RollingStats
from app.stream_client import EventSource
from app.summary import Summarizer
from app.vandalism import VandalismDetector


class FakeTime:
    def __init__(self):
        self.seconds = 0.0

    def __call__(self) -> float:
        return self.seconds


class FakeSource(EventSource):
    mode = "replay"

    async def lines(self):
        yield ""


class RecordingBroadcaster:
    """Remembers messages instead of sending them."""

    def __init__(self):
        self.messages: list[dict] = []

    def send(self, message: dict) -> None:
        self.messages.append(message)


def make_line(id: int, timestamp: float = 1000, **extra) -> str:
    edit = {"id": id, "type": "edit", "wiki": "enwiki", "title": "Mars", "timestamp": timestamp}
    return json.dumps(edit | extra)


def make_pipeline(
    time: FakeTime | None = None,
) -> tuple[Pipeline, RecordingBroadcaster, FakeSource]:
    time = time or FakeTime()
    source, broadcaster = FakeSource(), RecordingBroadcaster()
    stats, clock = RollingStats(), StreamClock(monotonic=time)
    ai = FakeProvider([])
    summarizer = Summarizer(ai, stats, clock, broadcaster, monotonic=time)
    reviewer = FlagReviewer(ai, VandalismDetector(), broadcaster, monotonic=time)
    pipeline = Pipeline(
        source, stats, clock, broadcaster, summarizer, reviewer, monotonic=time
    )
    return pipeline, broadcaster, source


def ids(message: dict) -> list[str]:
    return [edit["id"] for edit in message["edits"]]


# --- StreamClock ---


def test_clock_has_no_time_before_the_first_edit():
    assert StreamClock().now() is None


def test_clock_keeps_moving_when_edits_stop():
    time = FakeTime()
    clock = StreamClock(monotonic=time)
    clock.observe(1000)
    time.seconds = 30
    assert clock.now() == 1030


def test_clock_follows_the_replay_speed():
    time = FakeTime()
    clock = StreamClock(speed=5, monotonic=time)
    clock.observe(1000)
    time.seconds = 2
    assert clock.now() == 1010


def test_late_edit_does_not_move_the_clock_back():
    clock = StreamClock(monotonic=FakeTime())
    clock.observe(1000)
    clock.observe(923)
    assert clock.now() == 1000


def test_one_big_jump_is_ignored_but_two_in_a_row_are_believed():
    clock = StreamClock(monotonic=FakeTime())
    clock.observe(1000)
    clock.observe(9000)
    assert clock.now() == 1000
    clock.observe(1001)  # back to normal, so the jump was a bad timestamp
    clock.observe(9000)
    assert clock.now() == 1001
    clock.observe(9001)
    assert clock.now() == 9001


# --- Pipeline ---


def test_edits_are_sent_in_one_batch_and_only_once():
    pipeline, broadcaster, _ = make_pipeline()
    pipeline.handle_line(make_line(1))
    pipeline.handle_line(make_line(2))
    pipeline.publish_edits()
    pipeline.publish_edits()  # nothing new, so nothing is sent

    assert len(broadcaster.messages) == 1
    assert broadcaster.messages[0]["type"] == "edits"
    assert ids(broadcaster.messages[0]) == ["enwiki:1", "enwiki:2"]


def test_bad_lines_and_duplicates_are_counted_not_sent():
    pipeline, broadcaster, _ = make_pipeline()
    for line in [make_line(1), make_line(1), "not json"]:
        pipeline.handle_line(line)
    pipeline.publish_edits()

    assert ids(broadcaster.messages[0]) == ["enwiki:1"]
    health = pipeline.health()
    assert health["accepted"] == 1
    assert health["skipped"] == {"duplicate": 1, "malformed": 1}


def test_snapshot_has_only_edits_that_were_already_sent():
    # Otherwise a new browser would get the waiting edits twice.
    pipeline, _, _ = make_pipeline()
    pipeline.handle_line(make_line(1))
    pipeline.publish_edits()
    pipeline.handle_line(make_line(2))

    snapshot = pipeline.snapshot()
    assert ids(snapshot) == ["enwiki:1"]
    assert snapshot["stats"]["edits_per_minute"] == 2
    assert snapshot["stats"]["top_pages"] == [{"wiki": "enwiki", "title": "Mars", "edits": 2}]
    assert snapshot["stats"]["top_articles"] == []  # these lines do not say it is an article


def test_snapshot_is_limited_to_the_latest_200_edits():
    pipeline, _, _ = make_pipeline()
    for id in range(250):
        pipeline.handle_line(make_line(id))
    pipeline.publish_edits()
    edits = ids(pipeline.snapshot())
    assert len(edits) == 200
    assert edits[-1] == "enwiki:249"


def test_status_is_sent_only_when_it_changes():
    pipeline, broadcaster, source = make_pipeline()
    pipeline.publish_status()
    pipeline.publish_status()
    source.connected = True
    pipeline.publish_status()
    assert [message["connected"] for message in broadcaster.messages] == [False, True]


def test_restart_clears_everything_so_the_recording_can_play_again():
    pipeline, broadcaster, _ = make_pipeline()
    pipeline.handle_line(make_line(1))
    pipeline.publish_edits()
    pipeline.restart()

    cleared = broadcaster.messages[-1]
    assert cleared["type"] == "snapshot"
    assert cleared["edits"] == []
    assert cleared["stats"]["edits_per_minute"] == 0
    assert cleared["summary"]["text"] is None

    pipeline.handle_line(make_line(1))  # not a duplicate any more
    pipeline.publish_edits()
    assert ids(broadcaster.messages[-1]) == ["enwiki:1"]


def test_suspicious_edit_is_flagged_once_and_forgotten_on_restart():
    pipeline, broadcaster, _ = make_pipeline()
    blanked = make_line(1, length={"old": 300, "new": 0})
    pipeline.handle_line(blanked)
    pipeline.handle_line(blanked)  # a duplicate
    assert [message["type"] for message in broadcaster.messages] == ["flag"]
    assert len(pipeline.snapshot()["flags"]) == 1
    pipeline.restart()
    assert pipeline.snapshot()["flags"] == []


def test_health_before_the_first_edit():
    pipeline, _, _ = make_pipeline()
    assert pipeline.health() == {
        "status": "degraded",
        "mode": "replay",
        "connected": False,
        "last_event_time": None,
        "seconds_since_last_event": None,
        "accepted": 0,
        "skipped": {},
    }


def test_health_shows_the_last_edit_and_how_long_ago_it_came():
    time = FakeTime()
    pipeline, _, source = make_pipeline(time)
    source.connected = True
    pipeline.handle_line(make_line(1, timestamp=1794995990))
    time.seconds = 20  # the stream clock is now ahead of the next edit
    pipeline.handle_line(make_line(2, timestamp=1794996000))
    time.seconds = 22.5

    health = pipeline.health()
    assert health["status"] == "ok"
    assert health["last_event_time"] == "2026-11-18T10:00:00+00:00"
    assert health["seconds_since_last_event"] == 2.5


def test_stats_are_warming_up_until_there_is_a_full_minute_of_data():
    time = FakeTime()
    pipeline, _, _ = make_pipeline(time)

    def warming_up() -> bool:
        return pipeline.snapshot()["stats"]["warming_up"]

    assert warming_up()  # no edits yet
    pipeline.handle_line(make_line(1))
    time.seconds = 59
    assert warming_up()
    time.seconds = 60
    assert not warming_up()
    pipeline.restart()
    assert warming_up()

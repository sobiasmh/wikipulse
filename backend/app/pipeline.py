"""Connects everything: source -> clean events -> statistics -> browsers."""

import asyncio
import itertools
import logging
import time
from collections import Counter, deque
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime

from app.broadcast import Broadcaster
from app.events import Event, SkipEvent, parse_event
from app.stats import MINUTE, RollingStats
from app.stream_client import EventSource

PUBLISH_INTERVAL = 0.25  # seconds between batches of edits
TICKS_PER_STATS = 4  # so statistics go out once a second
SNAPSHOT_EDITS = 200
RESTART_DELAY = 3  # seconds between the end of a recording and playing it again
MAX_CLOCK_JUMP = 60  # seconds

logger = logging.getLogger(__name__)


class StreamClock:
    """Tells the stream's own time: the newest edit's time, plus the time passed since.

    This does not depend on the computer's clock being right, and it works for an old
    recording too. If the stream stops, the clock keeps going, so old edits still expire.
    """

    def __init__(self, speed: float = 1.0, monotonic: Callable[[], float] = time.monotonic):
        self._speed = speed
        self._monotonic = monotonic  # a stopwatch that never jumps, unlike the wall clock
        self.reset()

    def reset(self) -> None:
        self._newest: float | None = None
        self._seen_at = 0.0
        self._ignored_jump = False

    def now(self) -> float | None:
        """The stream's time, or None before the first edit."""
        if self._newest is None:
            return None
        return self._newest + (self._monotonic() - self._seen_at) * self._speed

    def observe(self, timestamp: float) -> None:
        now = self.now()
        if now is not None:
            if timestamp <= now:
                return
            # One edit far in the future is probably a bad timestamp, so ignore it.
            # Two in a row mean time really has moved on.
            if timestamp > now + MAX_CLOCK_JUMP and not self._ignored_jump:
                self._ignored_jump = True
                return
        self._ignored_jump = False
        self._newest = timestamp
        self._seen_at = self._monotonic()


class Pipeline:
    def __init__(
        self,
        source: EventSource,
        stats: RollingStats,
        clock: StreamClock,
        broadcaster: Broadcaster,
        monotonic: Callable[[], float] = time.monotonic,
    ):
        self._source = source
        self._stats = stats
        self._clock = clock
        self._broadcaster = broadcaster
        self._monotonic = monotonic
        self._waiting: list[Event] = []  # edits not sent to browsers yet
        self._recent: deque[Event] = deque(maxlen=SNAPSHOT_EDITS)  # edits already sent
        self._last_status: dict | None = None
        self._started_at: float | None = None  # stream time of the first edit
        self._accepted = 0
        self._skipped: Counter[str] = Counter()  # reason -> how many
        self._last_edit_time: float | None = None  # when it happened
        self._last_accepted_at: float | None = None  # when it reached us
        self._crashed = False

    async def run(self) -> None:
        """Read and publish until cancelled."""
        try:
            async with asyncio.TaskGroup() as tasks:
                tasks.create_task(self._read())
                tasks.create_task(self._publish())
        except Exception:
            logger.exception("The pipeline stopped because of a bug")
            self._crashed = True
            self.publish_status()  # so dashboards do not just freeze
            raise

    async def _read(self) -> None:
        while True:
            async for line in self._source.lines():
                self.handle_line(line)
            # Only a recording ends. Play it again from the start.
            await asyncio.sleep(RESTART_DELAY)
            self.restart()

    async def _publish(self) -> None:
        for tick in itertools.count():
            self.publish_edits()
            self.publish_status()
            if tick % TICKS_PER_STATS == 0:
                self._broadcaster.send(self._stats_message())
            await asyncio.sleep(PUBLISH_INTERVAL)

    def handle_line(self, line: str) -> None:
        try:
            event = parse_event(line)
        except SkipEvent as skipped:
            self._skipped[skipped.reason] += 1
            return
        if not self._stats.add(event):
            self._skipped["duplicate"] += 1
            return
        self._accepted += 1
        self._last_edit_time = event.timestamp
        self._last_accepted_at = self._monotonic()
        self._clock.observe(event.timestamp)
        if self._started_at is None:
            self._started_at = event.timestamp
        self._waiting.append(event)

    def publish_edits(self) -> None:
        if self._waiting:
            edits = [asdict(event) for event in self._waiting]
            self._recent.extend(self._waiting)
            self._waiting = []
            self._broadcaster.send({"type": "edits", "edits": edits})

    def publish_status(self) -> None:
        """Send the status only when it has changed."""
        status = self._status_message()
        if status != self._last_status:
            self._last_status = status
            self._broadcaster.send(status)

    def restart(self) -> None:
        """Forget everything, and tell browsers to do the same."""
        self._stats.clear()
        self._clock.reset()
        self._started_at = None
        self._waiting = []
        self._recent.clear()
        self._broadcaster.send(self.snapshot())

    def snapshot(self) -> dict:
        """Everything a newly connected browser needs. Edits are oldest first."""
        return {
            "type": "snapshot",
            "edits": [asdict(event) for event in self._recent],
            "stats": self._stats_message(),
            "status": self._status_message(),
        }

    def health(self) -> dict:
        happened, received = self._last_edit_time, self._last_accepted_at
        if self._crashed:
            status = "stopped"  # only a restart will help
        elif self._source.connected:
            status = "ok"
        else:
            status = "degraded"  # the source reconnects by itself
        return {
            "status": status,
            "mode": self._source.mode,
            "connected": self._connected,
            "last_event_time": None
            if happened is None
            else datetime.fromtimestamp(happened, UTC).isoformat(),
            "seconds_since_last_event": None
            if received is None
            else round(self._monotonic() - received, 1),
            "accepted": self._accepted,
            "skipped": dict(self._skipped),
        }

    @property
    def _connected(self) -> bool:
        return self._source.connected and not self._crashed

    def _stats_message(self) -> dict:
        now = self._clock.now()
        if now is None:  # no edits yet
            return {
                "type": "stats",
                "edits_per_minute": 0,
                "top_pages": [],
                "warming_up": True,
            }
        return {
            "type": "stats",
            "edits_per_minute": self._stats.edits_per_minute(now),
            "top_pages": [asdict(page) for page in self._stats.top_pages(now)],
            # With less than a minute of data, edits per minute looks too low.
            "warming_up": now - self._started_at < MINUTE,
        }

    def _status_message(self) -> dict:
        return {
            "type": "status",
            "mode": self._source.mode,
            "connected": self._connected,
        }

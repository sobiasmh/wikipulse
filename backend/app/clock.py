"""The stream's own time."""

import time
from collections.abc import Callable

MAX_CLOCK_JUMP = 60  # seconds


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

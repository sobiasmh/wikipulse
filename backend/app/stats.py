"""Rolling statistics over recent edits. Pure logic: no network and no clock of its own."""

from collections import Counter, OrderedDict
from dataclasses import dataclass

from app.events import Event

MINUTE = 60
TOP_PAGES_WINDOW = 5 * MINUTE
TOP_PAGES_LIMIT = 10
MAX_REMEMBERED_IDS = 20_000


@dataclass(frozen=True)
class PageCount:
    wiki: str
    title: str
    edits: int


class RollingStats:
    """The caller passes in `now`, so live mode, replay mode and tests can each use their own time."""

    def __init__(self, max_remembered_ids: int = MAX_REMEMBERED_IDS):
        self._max_remembered_ids = max_remembered_ids
        self._seen_ids: OrderedDict[str, None] = OrderedDict()  # oldest first
        self._events: list[Event] = []  # in arrival order, not time order

    def clear(self) -> None:
        self._seen_ids.clear()
        self._events.clear()

    def add(self, event: Event) -> bool:
        """Record an edit. Returns False if it is a duplicate."""
        if event.id in self._seen_ids:
            return False
        self._seen_ids[event.id] = None
        if len(self._seen_ids) > self._max_remembered_ids:
            self._seen_ids.popitem(last=False)  # forget the oldest
        self._events.append(event)
        return True

    def edits_per_minute(self, now: float) -> int:
        return len(self._events_in_last(MINUTE, now))

    def top_pages(self, now: float, articles_only: bool = False) -> list[PageCount]:
        counts = Counter(
            (event.wiki, event.title)
            for event in self._events_in_last(TOP_PAGES_WINDOW, now)
            if event.is_article or not articles_only
        )
        # Most edits first. Ties go by wiki then title, so rows do not jump around.
        ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return [
            PageCount(wiki, title, edits)
            for (wiki, title), edits in ranked[:TOP_PAGES_LIMIT]
        ]

    def _events_in_last(self, seconds: int, now: float) -> list[Event]:
        # Forget anything too old for the longest window, so the list cannot grow forever.
        self._events = [e for e in self._events if e.timestamp > now - TOP_PAGES_WINDOW]
        # Late events make the list unsorted, so check every timestamp.
        return [e for e in self._events if now - seconds < e.timestamp <= now]

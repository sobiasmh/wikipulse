"""Turns one raw line from Wikimedia into a clean Event, or says why it was skipped."""

import json
from dataclasses import dataclass
from datetime import datetime

# Seconds since 1970 have 10 digits today and milliseconds have 13, so any
# value above this must be milliseconds.
MAX_SECONDS = 100_000_000_000


class SkipEvent(Exception):
    """The line is not a usable edit. `reason` lets the caller count why."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Event:
    id: str
    type: str  # "edit" or "new"
    wiki: str
    title: str
    user: str
    comment: str
    bot: bool
    timestamp: float  # when the edit happened, in seconds since 1970
    size_change: int | None  # in bytes; None means unknown, which is not the same as 0
    new_size: int | None  # the page's size after the edit; 0 means it was left empty
    url: str | None
    is_article: bool  # a Wikipedia article, not a talk page, user page, file or Wikidata item


def parse_event(line: str) -> Event:
    """Return a clean Event, or raise SkipEvent."""
    try:
        raw = json.loads(line)
    except ValueError:
        raise SkipEvent("malformed") from None
    if not isinstance(raw, dict):
        raise SkipEvent("malformed")

    meta = _dict(raw.get("meta"))
    if meta.get("domain") == "canary":
        raise SkipEvent("canary")

    event_type = raw.get("type")
    if event_type not in ("edit", "new"):
        raise SkipEvent("not_an_edit")

    wiki = _text(raw.get("wiki"))
    title = _text(raw.get("title"))
    event_id = _event_id(raw, meta, wiki)
    timestamp = _timestamp(raw, meta)
    if not wiki or not title or event_id is None or timestamp is None:
        raise SkipEvent("missing_field")

    return Event(
        id=event_id,
        type=event_type,
        wiki=wiki,
        title=title,
        user=_text(raw.get("user")) or "unknown",
        comment=_text(raw.get("comment")),
        bot=raw.get("bot") is True,
        timestamp=timestamp,
        size_change=_size_change(raw, event_type),
        new_size=_new_size(raw),
        url=_safe_url(raw.get("title_url")),
        is_article=_is_article(raw),
    )


def _dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _is_number(value: object) -> bool:
    # Python treats True and False as numbers, so rule them out.
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _event_id(raw: dict, meta: dict, wiki: str) -> str | None:
    if _text(meta.get("id")):
        return meta["id"]
    # The top-level id is only unique within one wiki, so include the wiki.
    if raw.get("id") is not None:
        return f"{wiki}:{raw['id']}"
    return None


def _timestamp(raw: dict, meta: dict) -> float | None:
    value = raw.get("timestamp")
    if _is_number(value):
        return value / 1000 if value > MAX_SECONDS else float(value)
    try:
        return datetime.fromisoformat(_text(meta.get("dt"))).timestamp()
    except ValueError:
        return None


def _size_change(raw: dict, event_type: str) -> int | None:
    length = _dict(raw.get("length"))
    old, new = length.get("old"), length.get("new")
    if old is None and event_type == "new":
        old = 0  # a new page starts from nothing
    if _is_number(old) and _is_number(new):
        return new - old
    return None


def _new_size(raw: dict) -> int | None:
    new = _dict(raw.get("length")).get("new")
    return new if _is_number(new) else None


def _is_article(raw: dict) -> bool:
    # Namespace 0 holds a wiki's main content. On Wikipedia, that means articles.
    namespace = raw.get("namespace")
    is_main_content = _is_number(namespace) and namespace == 0
    return is_main_content and _text(raw.get("server_name")).endswith(".wikipedia.org")


def _safe_url(value: object) -> str | None:
    """Only allow web links, so a "javascript:" link can never reach the browser."""
    url = _text(value)
    return url if url.lower().startswith(("http://", "https://")) else None

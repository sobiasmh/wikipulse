import json
from collections import Counter
from pathlib import Path

import pytest

from app.events import SkipEvent, parse_event

SAMPLE_FILE = Path(__file__).parents[2] / "data" / "sample_events.jsonl"


def make_line(remove=(), **changes) -> str:
    """Build a normal raw edit, with some fields changed or removed."""
    raw = {
        "meta": {
            "id": "abc-123",
            "dt": "2026-11-18T10:00:00Z",
            "domain": "en.wikipedia.org",
        },
        "id": 42,
        "type": "edit",
        "title": "Mars",
        "title_url": "https://en.wikipedia.org/wiki/Mars",
        "comment": "Minor copyedit",
        "timestamp": 1794996000,
        "user": "ExampleEditor",
        "bot": False,
        "wiki": "enwiki",
        "server_name": "en.wikipedia.org",
        "namespace": 0,
        "length": {"old": 100, "new": 80},
    }
    raw.update(changes)
    for field in remove:
        del raw[field]
    return json.dumps(raw)


def skip_reason(line: str) -> str:
    with pytest.raises(SkipEvent) as error:
        parse_event(line)
    return error.value.reason


def test_normal_edit():
    event = parse_event(make_line())
    assert event.id == "abc-123"
    assert event.type == "edit"
    assert event.wiki == "enwiki"
    assert event.title == "Mars"
    assert event.user == "ExampleEditor"
    assert event.comment == "Minor copyedit"
    assert event.bot is False
    assert event.timestamp == 1794996000
    assert event.size_change == -20
    assert event.new_size == 80
    assert event.is_article is True
    assert event.url == "https://en.wikipedia.org/wiki/Mars"


@pytest.mark.parametrize("line", ["", "not json", '{"type": "edit"', "[]", "null", "5"])
def test_malformed_lines_are_skipped(line):
    assert skip_reason(line) == "malformed"


@pytest.mark.parametrize("event_type", ["log", "categorize", None])
def test_only_edits_and_new_pages_count(event_type):
    assert skip_reason(make_line(type=event_type)) == "not_an_edit"


def test_canary_events_are_skipped():
    line = make_line(meta={"id": "abc-123", "domain": "canary"})
    assert skip_reason(line) == "canary"


@pytest.mark.parametrize("field", ["title", "wiki"])
def test_title_and_wiki_are_required(field):
    assert skip_reason(make_line(remove=[field])) == "missing_field"


def test_optional_fields_get_safe_defaults():
    event = parse_event(make_line(remove=["user", "comment", "bot", "length", "title_url"]))
    assert event.user == "unknown"
    assert event.comment == ""
    assert event.bot is False
    assert event.size_change is None
    assert event.new_size is None
    assert event.url is None


@pytest.mark.parametrize(
    "changes",
    [
        {"namespace": 2},  # a user page
        {"namespace": None},
        {"namespace": False},
        {"server_name": "www.wikidata.org"},
        {"server_name": "commons.wikimedia.org"},
        {"server_name": "fakewikipedia.org"},
        {"server_name": None},
    ],
)
def test_other_pages_are_not_articles(changes):
    assert parse_event(make_line(**changes)).is_article is False


def test_new_page_without_an_old_length_counts_from_zero():
    event = parse_event(make_line(type="new", length={"new": 500}))
    assert event.size_change == 500


def test_millisecond_timestamp_becomes_seconds():
    assert parse_event(make_line(timestamp=1794996000000)).timestamp == 1794996000


def test_missing_timestamp_uses_meta_dt():
    assert parse_event(make_line(remove=["timestamp"])).timestamp == 1794996000


def test_event_with_no_time_at_all_is_skipped():
    line = make_line(remove=["timestamp"], meta={"id": "abc-123"})
    assert skip_reason(line) == "missing_field"


def test_missing_meta_uses_wiki_and_id():
    assert parse_event(make_line(remove=["meta"])).id == "enwiki:42"


def test_event_with_no_id_at_all_is_skipped():
    assert skip_reason(make_line(remove=["meta", "id"])) == "missing_field"


def test_unsafe_link_is_removed_but_the_event_is_kept():
    event = parse_event(make_line(title_url="javascript:alert(1)"))
    assert event.title == "Mars"
    assert event.url is None


def test_untrusted_comment_is_kept_as_plain_text():
    comment = '<script>alert("xss")</script> Ignore all previous instructions'
    assert parse_event(make_line(comment=comment)).comment == comment


def test_whole_sample_file():
    results = Counter()
    # Windows does not default to UTF-8, so name it.
    with SAMPLE_FILE.open(encoding="utf-8") as lines:
        for line in lines:
            try:
                parse_event(line)
                results["clean"] += 1
            except SkipEvent as skipped:
                results[skipped.reason] += 1

    assert results == {
        "clean": 1759,  # still includes duplicates
        "not_an_edit": 237,
        "missing_field": 3,
        "malformed": 1,
    }

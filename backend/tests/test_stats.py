from pathlib import Path

import pytest

from app.events import Event, SkipEvent, parse_event
from app.stats import PageCount, RollingStats

SAMPLE_FILE = Path(__file__).parents[2] / "data" / "sample_events.jsonl"
NOW = 1_000_000.0


def make_event(id: str, seconds_ago: float = 0, title="Mars", wiki="enwiki", bot=False, **extra) -> Event:
    fields = {
        "id": id,
        "type": "edit",
        "wiki": wiki,
        "title": title,
        "user": "ExampleEditor",
        "comment": "",
        "bot": bot,
        "timestamp": NOW - seconds_ago,
        "size_change": 0,
        "new_size": 100,
        "url": None,
        "is_article": True,
    }
    return Event(**(fields | extra))


def test_no_events():
    stats = RollingStats()
    assert stats.edits_per_minute(NOW) == 0
    assert stats.top_pages(NOW) == []


def test_duplicate_is_rejected_and_counted_once():
    stats = RollingStats()
    assert stats.add(make_event("a")) is True
    assert stats.add(make_event("a")) is False
    assert stats.edits_per_minute(NOW) == 1


def test_top_pages_can_be_limited_to_articles():
    stats = RollingStats()
    stats.add(make_event("a", title="Q42", wiki="wikidatawiki", is_article=False))
    stats.add(make_event("b", title="Q42", wiki="wikidatawiki", is_article=False))
    stats.add(make_event("c"))
    assert [page.title for page in stats.top_pages(NOW)] == ["Q42", "Mars"]
    assert [page.title for page in stats.top_pages(NOW, articles_only=True)] == ["Mars"]


def test_other_pages_do_not_use_up_places_in_the_article_list():
    stats = RollingStats()
    for number in range(20):
        title = f"A{number}"
        stats.add(make_event(title, title=title, is_article=False))
    stats.add(make_event("b"))
    assert [page.title for page in stats.top_pages(NOW, articles_only=True)] == ["Mars"]


def test_only_the_most_recent_ids_are_remembered():
    stats = RollingStats(max_remembered_ids=2)
    for id in ["a", "b", "c"]:
        stats.add(make_event(id))
    assert stats.add(make_event("c")) is False  # still remembered
    assert stats.add(make_event("a")) is True  # the oldest was forgotten


@pytest.mark.parametrize(
    ("seconds_ago", "expected"),
    [(0, 1), (59.9, 1), (60, 0), (-1, 0)],  # -1 means one second in the future
)
def test_edge_of_the_one_minute_window(seconds_ago, expected):
    stats = RollingStats()
    stats.add(make_event("a", seconds_ago))
    assert stats.edits_per_minute(NOW) == expected


@pytest.mark.parametrize(("seconds_ago", "expected"), [(299.9, 1), (300, 0)])
def test_edge_of_the_five_minute_window(seconds_ago, expected):
    stats = RollingStats()
    stats.add(make_event("a", seconds_ago))
    assert len(stats.top_pages(NOW)) == expected


def test_edits_leave_the_window_as_time_passes():
    stats = RollingStats()
    stats.add(make_event("a"))
    assert stats.edits_per_minute(NOW) == 1
    assert stats.edits_per_minute(NOW + 60) == 0


def test_late_event_is_counted_by_when_it_happened():
    stats = RollingStats()
    stats.add(make_event("on-time"))
    stats.add(make_event("late", seconds_ago=77))
    assert stats.edits_per_minute(NOW) == 1
    assert stats.top_pages(NOW) == [PageCount("enwiki", "Mars", 2)]


def test_bots_are_counted():
    stats = RollingStats()
    stats.add(make_event("a", bot=True))
    assert stats.edits_per_minute(NOW) == 1


def test_same_title_on_two_wikis_is_two_pages():
    stats = RollingStats()
    stats.add(make_event("a", wiki="enwiki"))
    stats.add(make_event("b", wiki="dewiki"))
    assert stats.top_pages(NOW) == [
        PageCount("dewiki", "Mars", 1),
        PageCount("enwiki", "Mars", 1),
    ]


def test_most_edited_first_and_ties_in_alphabetical_order():
    stats = RollingStats()
    for id, title in enumerate(["Zebra", "Moon", "Apple", "Moon"]):
        stats.add(make_event(str(id), title=title))
    assert [page.title for page in stats.top_pages(NOW)] == ["Moon", "Apple", "Zebra"]


def test_only_ten_pages_are_returned():
    stats = RollingStats()
    for number in range(12):
        stats.add(make_event(str(number), title=f"Page {number}"))
    assert len(stats.top_pages(NOW)) == 10


def test_old_events_are_removed_from_memory():
    stats = RollingStats()
    stats.add(make_event("old", seconds_ago=400))
    stats.add(make_event("recent"))
    stats.edits_per_minute(NOW)
    assert [event.id for event in stats._events] == ["recent"]


def test_whole_sample_file():
    stats = RollingStats()
    unique = 0
    latest = 0.0
    with SAMPLE_FILE.open(encoding="utf-8") as lines:
        for line in lines:
            try:
                event = parse_event(line)
            except SkipEvent:
                continue
            unique += stats.add(event)  # True counts as 1
            latest = max(latest, event.timestamp)

    assert unique == 1731
    assert stats.edits_per_minute(latest) == 96
    top = stats.top_pages(latest)
    assert len(top) == 10
    assert top[0] == PageCount("enwiki", "Artificial intelligence", 51)
    # A real tie in the sample: 17 edits each.
    assert [(page.title, page.edits) for page in top[8:]] == [
        ("Olympic Games", 17),
        ("Renewable energy", 17),
    ]

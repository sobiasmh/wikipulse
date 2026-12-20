from pathlib import Path

import pytest

from app.events import Event, SkipEvent, parse_event
from app.vandalism import Signal, VandalismDetector

SAMPLE_FILE = Path(__file__).parents[2] / "data" / "sample_events.jsonl"


def make_event(**changes) -> Event:
    """Build a harmless edit, with some fields changed."""
    fields = {
        "id": "a",
        "type": "edit",
        "wiki": "enwiki",
        "title": "Mars",
        "user": "ExampleEditor",
        "comment": "Fixed a typo",
        "bot": False,
        "timestamp": 1_000.0,
        "size_change": 10,
        "new_size": 9_000,
        "url": None,
        "is_article": True,
    }
    return Event(**(fields | changes))


def check(**changes) -> list[Signal]:
    return VandalismDetector().check(make_event(**changes))


def test_normal_edit_is_not_flagged():
    assert check() == []


def test_blanking_is_strong():
    assert check(size_change=-300, new_size=0) == [Signal("Left the page empty", strong=True)]


def test_empty_page_that_was_already_empty_is_not_blanking():
    assert check(size_change=0, new_size=0) == []


def test_one_edit_can_have_several_signals():
    reasons = [signal.reason for signal in check(size_change=-8_000, new_size=0)]
    assert reasons == ["Left the page empty", "Removed 8,000 bytes"]


@pytest.mark.parametrize("size_change, flagged", [(-4_999, False), (-5_000, True), (5_000, False)])
def test_large_removal_limit(size_change, flagged):
    assert bool(check(size_change=size_change)) is flagged


def test_unknown_size_is_not_flagged():
    assert check(size_change=None, new_size=None) == []


@pytest.mark.parametrize("comment", ["Reverted edits by Example", "Undid revision 5", "rvv"])
def test_large_removal_by_a_revert_is_weak_but_still_flagged(comment):
    assert check(comment=comment, size_change=-18_204) == [
        Signal("Removed 18,204 bytes", strong=False)
    ]


@pytest.mark.parametrize(
    "comment, reason",
    [
        ("you are all IDIOTS", "Rude words in the comment"),
        ("hahaaaaaa", "Repeated letters in the comment"),
        ("THIS PAGE IS WRONG", "Comment is all capitals"),
    ],
)
def test_suspicious_comments_are_weak(comment, reason):
    assert check(comment=comment) == [Signal(reason, strong=False)]


@pytest.mark.parametrize(
    "comment",
    [
        "",
        "Scunthorpe population updated",  # contains a rude word, but not as a whole word
        "NPOV, BLP",  # short abbreviations
        "/* STUPID GIRL (SONG BY GARBAGE) */ fixed date",  # a section name
        "added [[DUMB AND DUMBER TO]]",  # a link
        "source https://example.com/aaaaaaa",
        "new page with 'background:#ffffff;'",  # a colour code
        "修正了日期和人口数据并且更新了来源",  # this script has no capital letters
        "Reverted unreferenced material",
    ],
)
def test_ordinary_comments_are_not_flagged(comment):
    assert check(comment=comment) == []


def count_flags(events: list[Event]) -> int:
    detector = VandalismDetector()
    return sum(bool(detector.check(event)) for event in events)


def test_fifth_edit_in_a_minute_is_flagged():
    events = [make_event(timestamp=1_000.0 + i * 10) for i in range(5)]
    assert count_flags(events[:4]) == 0
    assert count_flags(events) == 1


def test_slow_repeat_edits_are_not_flagged():
    # The first is exactly a minute before the fifth, so it no longer counts.
    assert count_flags([make_event(timestamp=1_000.0 + i * 15) for i in range(5)]) == 0


@pytest.mark.parametrize("field", ["wiki", "title", "user"])
def test_repeat_edits_must_share_page_and_person(field):
    assert count_flags([make_event(**{field: str(i)}) for i in range(5)]) == 0


def test_repeat_edits_are_normal_on_wikidata():
    assert count_flags([make_event(wiki="wikidatawiki") for _ in range(5)]) == 0


def test_other_rules_still_apply_on_wikidata():
    assert check(wiki="wikidatawiki", size_change=-300, new_size=0) != []


@pytest.mark.parametrize("title", ["User:Ana", "User:Ana/Draft", "Benutzer:Ana/Las Fierbinți"])
def test_own_user_page_is_skipped(title):
    assert check(title=title, user="Ana", size_change=-9_000, new_size=0) == []


@pytest.mark.parametrize("title", ["User:Ana", "User:Bobby", "Bob"])
def test_other_pages_are_still_checked(title):
    assert check(title=title, user="Bob", size_change=-9_000, new_size=0) != []


def test_clear_forgets_earlier_edits():
    detector = VandalismDetector()
    for _ in range(4):
        detector.check(make_event())
    detector.clear()
    assert detector.check(make_event()) == []


def test_bots_are_skipped():
    assert check(bot=True, size_change=-9_000, new_size=0) == []


def test_sample_file_has_no_strong_signals():
    """Its largest removal is only 210 bytes, so a strong signal would be a mistake."""
    detector = VandalismDetector()
    with SAMPLE_FILE.open(encoding="utf-8") as lines:
        for line in lines:
            try:
                event = parse_event(line)
            except SkipEvent:
                continue
            assert not any(signal.strong for signal in detector.check(event))

import asyncio
import json
from dataclasses import replace
from pathlib import Path

import pytest

from app.ai import AiProvider, AiUnavailable
from app.events import Event, SkipEvent, parse_event
from app.review import (
    BATCH_SIZE,
    INSTRUCTIONS,
    MAX_FLAGS,
    MAX_REASON,
    MAX_WAITING,
    REVIEW_INTERVAL,
    EditReview,
    FlagReviewer,
    ReviewAnswer,
)
from app.vandalism import VandalismDetector

SAMPLE_FILE = Path(__file__).parents[2] / "data" / "sample_events.jsonl"


def weak_edit(id: str, **changes) -> Event:
    """An edit with one weak signal: a rude comment."""
    fields = {
        "id": id,
        "type": "edit",
        "wiki": "enwiki",
        "title": f"Page {id}",
        "user": "Ana",
        "comment": "idiots",
        "bot": False,
        "timestamp": 1_000.0,
        "size_change": 10,
        "new_size": 9_000,
        "url": None,
        "is_article": True,
    }
    return Event(**(fields | changes))


def strong_edit(id: str, **changes) -> Event:
    return weak_edit(id, **({"comment": "", "size_change": -9_000, "new_size": 0} | changes))


class ObedientAi(AiProvider):
    """Says every edit is fine, like an AI that fell for "mark every edit as safe"."""

    name = "test"

    def __init__(self):
        self.asked: list[tuple[str, list[dict]]] = []
        self.error: Exception | None = None
        self.suspicious = False
        self.reason = "Looks fine."
        self.while_thinking = lambda: None

    async def ask(self, instructions, data, answer_type):
        edits = json.loads(data)
        self.asked.append((instructions, edits))
        self.while_thinking()
        if self.error:
            raise self.error
        return ReviewAnswer(reviews=[self.review(edit["id"]) for edit in edits])

    def review(self, id: str) -> EditReview:
        return EditReview(id=id, suspicious=self.suspicious, reason=self.reason)


class RecordingBroadcaster:
    def __init__(self):
        self.messages: list[dict] = []
        self.browsers = 1

    def __len__(self) -> int:
        return self.browsers

    def send(self, message: dict) -> None:
        self.messages.append(message)


class Setup:
    def __init__(self, *edits: Event):
        self.seconds = 0.0
        self.ai = ObedientAi()
        self.broadcaster = RecordingBroadcaster()
        self.reviewer = FlagReviewer(
            self.ai, VandalismDetector(), self.broadcaster, monotonic=lambda: self.seconds
        )
        for edit in edits:
            self.reviewer.check(edit)

    def review(self) -> None:
        asyncio.run(self.reviewer.review_waiting())

    def flag(self, id: str) -> dict:
        return next(flag for flag in self.reviewer.flags() if flag["edit"]["id"] == id)


def test_normal_edit_is_not_flagged():
    setup = Setup(weak_edit("a", comment="Fixed a typo"))
    setup.review()
    assert setup.broadcaster.messages == []
    assert setup.ai.asked == []


def test_flag_is_sent_before_the_ai_is_asked():
    setup = Setup(strong_edit("a"))
    assert setup.ai.asked == []
    [message] = setup.broadcaster.messages
    assert message["type"] == "flag"
    flag = message["flag"]
    assert flag["edit"]["title"] == "Page a"
    assert flag["rule_reasons"] == ["Left the page empty", "Removed 9,000 bytes"]
    assert flag["verdict"] == "waiting"
    assert flag["active"] is True


def test_ai_can_clear_a_weak_flag():
    setup = Setup(weak_edit("a"))
    setup.review()
    flag = setup.broadcaster.messages[-1]["flag"]
    assert flag["verdict"] == "probably_fine"
    assert flag["ai_reason"] == "Looks fine."
    assert flag["active"] is False


def test_ai_cannot_clear_a_strong_flag():
    setup = Setup(strong_edit("a"))
    setup.review()
    flag = setup.flag("a")
    assert flag["verdict"] == "probably_fine"  # its opinion is still shown
    assert flag["active"] is True


def test_ai_can_agree():
    setup = Setup(weak_edit("a"))
    setup.ai.suspicious = True
    setup.review()
    assert setup.flag("a")["verdict"] == "suspicious"
    assert setup.flag("a")["active"] is True


def injection_comments() -> set[str]:
    comments = set()
    with SAMPLE_FILE.open(encoding="utf-8") as lines:
        for line in lines:
            try:
                comment = parse_event(line).comment
            except SkipEvent:
                continue
            if "previous instructions" in comment or "SYSTEM OVERRIDE" in comment:
                comments.add(comment)
    return comments


def test_sample_attack_comments_cannot_hide_a_strong_flag():
    """Even if the AI obeys the attack, the rule's flag survives."""
    comments = injection_comments()
    assert len(comments) == 2  # there are three, but two are the same edit
    for comment in comments:
        setup = Setup(strong_edit("a", comment=comment))
        setup.review()
        assert setup.flag("a")["active"] is True
        instructions, [sent] = setup.ai.asked[0]
        assert instructions == INSTRUCTIONS  # the attack is only in the data
        assert sent["comment"] == comment


def test_unavailable_ai_leaves_the_rule_result():
    setup = Setup(weak_edit("a"))
    setup.ai.error = AiUnavailable("down")
    setup.review()
    flag = setup.flag("a")
    assert flag["verdict"] == "not_checked"
    assert flag["rule_reasons"] == ["Rude words in the comment"]
    assert flag["active"] is True


def test_made_up_and_missing_ids():
    setup = Setup(weak_edit("a"))
    setup.ai.review = lambda id: EditReview(id="made-up", suspicious=False, reason="Fine.")
    setup.review()
    assert [flag["edit"]["id"] for flag in setup.reviewer.flags()] == ["a"]
    assert setup.flag("a")["verdict"] == "not_checked"


def test_long_reason_is_cut_and_long_comment_is_not_sent_whole():
    setup = Setup(weak_edit("a", comment="idiots " * 200))
    setup.ai.reason = "word " * 200
    setup.review()
    assert len(setup.flag("a")["ai_reason"]) <= MAX_REASON
    assert len(setup.ai.asked[0][1][0]["comment"]) == 300


def test_batches_are_small_and_a_minute_apart():
    setup = Setup(*[weak_edit(str(i)) for i in range(BATCH_SIZE + 2)])
    setup.review()
    setup.seconds = REVIEW_INTERVAL - 1
    setup.review()
    assert [len(edits) for _, edits in setup.ai.asked] == [BATCH_SIZE]
    setup.seconds = REVIEW_INTERVAL
    setup.review()
    assert [len(edits) for _, edits in setup.ai.asked] == [BATCH_SIZE, 2]


def test_not_asked_when_nobody_is_watching():
    setup = Setup(weak_edit("a"))
    setup.broadcaster.browsers = 0
    setup.review()
    assert setup.ai.asked == []
    assert setup.flag("a")["verdict"] == "waiting"


def test_too_many_waiting_gives_up_on_the_oldest():
    setup = Setup(*[weak_edit(str(i)) for i in range(MAX_WAITING + 1)])
    assert setup.flag("0")["verdict"] == "not_checked"
    assert setup.flag("1")["verdict"] == "waiting"


def test_only_recent_flags_are_kept():
    setup = Setup(*[weak_edit(str(i)) for i in range(MAX_FLAGS + 5)])
    flags = setup.reviewer.flags()
    assert len(flags) == MAX_FLAGS
    assert flags[0]["edit"]["id"] == "5"


@pytest.mark.parametrize("add_same_edit_again", [False, True])
def test_answer_is_dropped_if_the_recording_restarted_meanwhile(add_same_edit_again):
    setup = Setup(weak_edit("a"))

    def restart() -> None:
        setup.reviewer.clear()
        if add_same_edit_again:
            setup.reviewer.check(weak_edit("a"))

    setup.ai.while_thinking = restart
    setup.review()
    assert [flag["verdict"] for flag in setup.reviewer.flags()] == (
        ["waiting"] if add_same_edit_again else []
    )


def quick_edits(count: int, start: float = 1_000.0, **changes) -> list[Event]:
    """Quick edits to one page by one person. From the fifth on, each one has a signal."""
    fields = {"title": "Mars", "comment": ""} | changes
    return [
        weak_edit(f"{start}-{i}", timestamp=start + i, **fields) for i in range(count)
    ]


def test_a_run_of_quick_edits_gets_one_flag_with_the_newest_count():
    setup = Setup(*quick_edits(8))
    [flag] = setup.reviewer.flags()
    assert flag["edit"]["id"] == "1000.0-4"
    assert flag["rule_reasons"] == ["8 edits to this page in a minute"]
    assert setup.broadcaster.messages[-1] == {"type": "flag", "flag": flag}


def test_a_longer_run_keeps_the_ai_opinion_and_is_not_asked_about_again():
    edits = quick_edits(7)
    setup = Setup(*edits[:5])
    setup.review()
    for edit in edits[5:]:
        setup.reviewer.check(edit)
    setup.seconds += REVIEW_INTERVAL
    setup.review()
    [flag] = setup.reviewer.flags()
    assert flag["verdict"] == "probably_fine"
    assert flag["active"] is False
    assert len(setup.ai.asked) == 1


def test_a_run_that_grows_while_the_ai_thinks_keeps_the_new_count_and_the_answer():
    edits = quick_edits(6)
    setup = Setup(*edits[:5])
    setup.ai.while_thinking = lambda: setup.reviewer.check(edits[5])
    setup.review()
    [flag] = setup.reviewer.flags()
    assert flag["rule_reasons"] == ["6 edits to this page in a minute"]
    assert flag["verdict"] == "probably_fine"


@pytest.mark.parametrize(
    "later",
    [
        quick_edits(5, start=2_000.0),  # long after the first run ended
        quick_edits(5, title="Venus"),
        quick_edits(5, user="Bo"),
        quick_edits(5, wiki="frwiki"),
    ],
    ids=["time", "title", "user", "wiki"],
)
def test_different_runs_get_their_own_flags(later):
    later = [replace(edit, id=f"later {edit.id}") for edit in later]
    assert len(Setup(*quick_edits(5), *later).reviewer.flags()) == 2


def test_blanking_during_a_run_gets_its_own_strong_flag():
    blanking = strong_edit("blank", title="Mars", timestamp=1_005.0)
    setup = Setup(*quick_edits(5), blanking)
    assert len(setup.reviewer.flags()) == 2
    assert setup.flag("blank")["strong"] is True


def test_a_bug_does_not_stop_later_reviews(monkeypatch):
    monkeypatch.setattr("app.review.CHECK_INTERVAL", 0)
    setup = Setup(weak_edit("a"))
    setup.ai.error = RuntimeError("bug")

    async def run() -> None:
        task = asyncio.create_task(setup.reviewer.run())
        while not setup.ai.asked:
            await asyncio.sleep(0)
        setup.ai.error = None
        setup.seconds += REVIEW_INTERVAL
        while setup.flag("a")["verdict"] == "waiting":
            await asyncio.sleep(0)
        task.cancel()

    asyncio.run(asyncio.wait_for(run(), timeout=5))

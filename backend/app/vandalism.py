"""Cheap rules that spot possible vandalism, before any AI is asked.

The stream says how big an edit was, not what text changed, so these are only hints.
"""

import re
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass

from app.events import Event
from app.stats import MINUTE

LARGE_REMOVAL = 5_000  # bytes
REPEAT_EDITS = 5  # by one person, on one page, in a minute
REMEMBERED_EDITS = 2_000  # about two minutes of the live stream
# Wikidata saves every small field as its own edit, so many quick edits are normal there.
MANY_SMALL_EDITS_WIKIS = {"wikidatawiki"}
MIN_CAPITALS = 12  # shorter text is often an abbreviation

# Whole words only, so "Scunthorpe" is safe. English only.
INSULTS = re.compile(
    r"\b(idiots?|stupid|morons?|dumb|losers?|sucks|fuck\w*|shit\w*|bitch\w*|asshole\w*)\b",
    re.IGNORECASE,
)
REPEATED_LETTER = re.compile(r"([^\W\d_])\1{4,}", re.IGNORECASE)  # "aaaaa"
REVERT = re.compile(
    r"\b(revert(s|ed|ing)?|undid|undo|undone|rollback|rolled back|restored?|rvv?)\b",
    re.IGNORECASE,
)
# Wikipedia adds section names, links, web addresses and colour codes such as "#ffffff" to
# comments. Those are not the person's own words.
NOT_OWN_WORDS = re.compile(r"/\*.*?\*/|\[\[.*?\]\]|https?://\S+|#[0-9a-fA-F]{3,8}\b")


@dataclass(frozen=True)
class Signal:
    """One reason to look at an edit. The AI may not clear a strong one."""

    reason: str
    strong: bool
    is_run: bool = False  # about a run of edits, not only this one


class Rule(ABC):
    @abstractmethod
    def check(self, event: Event) -> Signal | None:
        """Return a signal if the edit looks suspicious."""

    def clear(self) -> None:
        """Forget earlier edits. Most rules look at one edit at a time, so have none."""


class Blanking(Rule):
    def check(self, event: Event) -> Signal | None:
        if event.new_size == 0 and event.size_change is not None and event.size_change < 0:
            return Signal("Left the page empty", strong=True)
        return None


class LargeRemoval(Rule):
    def check(self, event: Event) -> Signal | None:
        if event.size_change is None or event.size_change > -LARGE_REMOVAL:
            return None
        # Undoing vandalism often removes a lot of text too. Anyone can write "reverted",
        # though, so this makes the signal weaker instead of removing it.
        is_revert = REVERT.search(event.comment) is not None
        return Signal(f"Removed {-event.size_change:,} bytes", strong=not is_revert)


class SuspiciousComment(Rule):
    def check(self, event: Event) -> Signal | None:
        words = NOT_OWN_WORDS.sub(" ", event.comment)
        if INSULTS.search(words):
            return Signal("Rude words in the comment", strong=False)
        if REPEATED_LETTER.search(words):
            return Signal("Repeated letters in the comment", strong=False)
        letters = [c for c in words if c.isalpha()]
        if len(letters) >= MIN_CAPITALS and all(c.isupper() for c in letters):
            return Signal("Comment is all capitals", strong=False)
        return None


class RapidRepeatEdits(Rule):
    def __init__(self) -> None:
        # Each item is (page and person, time). The oldest drop out when it is full.
        self._recent: deque[tuple[tuple[str, str, str], float]] = deque(maxlen=REMEMBERED_EDITS)

    def check(self, event: Event) -> Signal | None:
        if event.wiki in MANY_SMALL_EDITS_WIKIS:
            return None
        key = (event.wiki, event.title, event.user)
        self._recent.append((key, event.timestamp))
        edits = sum(
            1
            for other, time in self._recent
            if other == key and event.timestamp - MINUTE < time <= event.timestamp
        )
        if edits >= REPEAT_EDITS:
            return Signal(f"{edits} edits to this page in a minute", strong=False, is_run=True)
        return None

    def clear(self) -> None:
        self._recent.clear()


class VandalismDetector:
    """Runs every rule on an edit. Adding a rule means adding a class to the list."""

    def __init__(self, rules: list[Rule] | None = None):
        if rules is None:
            rules = [Blanking(), LargeRemoval(), SuspiciousComment(), RapidRepeatEdits()]
        self._rules = rules

    def check(self, event: Event) -> list[Signal]:
        if event.bot:  # bots make big, fast edits as part of their job
            return []
        if _is_own_page(event):  # people often clear or rewrite their own page
            return []
        signals = [rule.check(event) for rule in self._rules]
        return [signal for signal in signals if signal is not None]

    def clear(self) -> None:
        for rule in self._rules:
            rule.clear()


def _is_own_page(event: Event) -> bool:
    """True for pages like "User:Ana" or "User:Ana/Draft" edited by Ana.

    Each language has its own word for "User", so compare only the part after the colon.
    """
    _, _, page = event.title.partition(":")
    return page.split("/")[0] == event.user

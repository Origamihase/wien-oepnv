"""A long WL notice says first what does not run (operator decision 03.12.2026).

KI-Wächter issues #2219 to #2225: the 1A notice of 17.-23.11.2026.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from src.feed_build.item_format import _format_item_content
from src.feed_build.wl_consequence import _wl_consequence_first
from src.feed_types import FeedItem

_LONG = (
    "Am Montag, den 23.11.2026 wird in der Zeit zwischen ca. 10:00 Uhr bis ca. 11:00 Uhr die Strauchgasse "
    "und Herrengasse, in 1010 Wien wegen einer Übung am Pollersperrsystem polizeilich gesperrt."
)
_CORE = "Ein Betrieb der Linie 1A ist nicht möglich."


def test_the_consequence_cut_off_moves_to_the_front() -> None:
    assert _wl_consequence_first([_LONG, _CORE], notice=True) == [f"{_CORE} {_LONG}"]


def test_a_consequence_the_cut_leaves_in_keeps_its_place() -> None:
    short = "Am Montag wird die Herrengasse gesperrt."
    assert _wl_consequence_first([short, _CORE], notice=True) == [short, _CORE]


def test_a_sentence_in_front_that_names_a_measure_keeps_the_order() -> None:
    sentences = [
        "Wegen des Erste Bank Vienna Night Run 2026 kommt es zu Verkehrseinschränkungen" + " im Bereich" * 15 + ".",
        "Linie D: Kein Betrieb zwischen Börse und Schwarzenbergplatz.",
    ]
    assert _wl_consequence_first(sentences, notice=True) == sentences


def test_only_notices_and_only_what_does_not_run() -> None:
    assert _wl_consequence_first([_LONG, _CORE], notice=False) == [_LONG, _CORE]
    detour = "Die Züge werden ab Knöllgasse zum Reumannplatz umgeleitet."
    assert _wl_consequence_first([_LONG, detour], notice=True) == [_LONG, detour]


# Code audit 2026-12-22: whether the consequence is shown is read from the
# summary the feed makes, not counted apart from it.
_SHORT = ["Am Montag wird die Herrengasse gesperrt.", "Grund ist eine Übung der Polizei."]
_RUNS_ON = (
    "Am Montag, den 23.11.2026 wird in der Zeit zwischen ca. 10:00 Uhr und ca. 11:00 Uhr die Herrengasse "
    "in 1010 Wien gesperrt.",
    "Die Linie 1A fährt dann nicht zwischen Michaelerplatz und Herrengasse, bitte benützen Sie die Linien U3 "
    "und 2A.",
)


def test_a_consequence_in_a_sentence_the_summary_leaves_out_moves_to_the_front() -> None:
    assert _wl_consequence_first([*_SHORT, _CORE], notice=True) == [f"{_CORE} {_SHORT[0]} {_SHORT[1]}"]


def test_a_second_sentence_that_runs_past_the_cut_moves_to_the_front() -> None:
    first, second = _RUNS_ON
    # The words "fährt dann nicht" end within 180 characters, the sentence does not.
    assert len(first) + 1 + second.index("nicht") + len("nicht") <= 180 < len(first) + 1 + len(second)
    assert _wl_consequence_first([first, second], notice=True) == [f"{second} {first}"]


def _first_sentence(length: int) -> str:
    base = "Am Montag wird die Herrengasse wegen einer Übung der Polizei gesperrt "
    return base + "x" * (length - len(base) - 1) + "."


@pytest.mark.parametrize(("length", "moved"), [(180, False), (181, True)])
def test_both_sentences_within_180_characters_keep_the_order(length: int, moved: bool) -> None:
    first = _first_sentence(length - 1 - len(_CORE))
    assert len(f"{first} {_CORE}") == length
    expected = [f"{_CORE} {first}"] if moved else [first, _CORE]
    assert _wl_consequence_first([first, _CORE], notice=True) == expected


@pytest.mark.parametrize(
    "text", [" ".join([*_SHORT, _CORE]), " ".join(_RUNS_ON)], ids=["third sentence", "runs past the cut"]
)
def test_the_feed_shows_the_consequence_first(text: str) -> None:
    now = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
    item: FeedItem = {
        "source": "Wiener Linien",
        "category": "Hinweis",
        "title": "1A: Polizeiübung",
        "link": "https://www.wienerlinien.at/",
        "description": text,
        "guid": "wl:test-consequence",
        "starts_at": now,
        "ends_at": None,
        "pubDate": now,
    }
    shown = _format_item_content(item, "test-consequence", now, None).desc_text_truncated
    assert shown.startswith(("Ein Betrieb der Linie 1A ist nicht möglich.", "Die Linie 1A fährt dann nicht"))

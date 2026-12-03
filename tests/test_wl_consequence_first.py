"""A long WL notice says first what does not run (operator decision 03.12.2026).

KI-Wächter issues #2219 to #2225: the 1A notice of 17.-23.11.2026.
"""

from __future__ import annotations

from src.feed_build.wl_consequence import _wl_consequence_first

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

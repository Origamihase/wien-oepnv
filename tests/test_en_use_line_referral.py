"""EN: WL's "Linie X … benützen" and "Züge der Linien X Halten bei …" (2026-12-03)."""

from __future__ import annotations

from src.feed_build.pretranslate import _normalise_for_translation
from src.feed_build.use_line_en import _use_line_as_referral


def test_use_line_at_a_clause_start_becomes_the_stock_referral() -> None:
    text = "Linie 25 in Tokiostraße benützen; Züge halten bei der Haltestelle der Linie 31."
    assert _use_line_as_referral(text) == (
        "Weichen Sie ersatzweise auf die Linie 25 in Tokiostraße; "
        "Züge halten bei der Haltestelle der Linie 31."
    )


def test_several_lines_and_a_dash_clause() -> None:
    assert _use_line_as_referral("Linien 5 und 12 benutzen.") == (
        "Weichen Sie ersatzweise auf die Linien 5 und 12."
    )
    assert _use_line_as_referral("Gleisschaden - Linie 11 benutzen") == (
        "Gleisschaden - Weichen Sie ersatzweise auf die Linie 11"
    )


def test_use_line_with_a_subject_stays() -> None:
    assert _use_line_as_referral("Bitte Linie 2 benützen.") == "Bitte Linie 2 benützen."


def test_vehicles_with_their_lines_and_a_capitalised_verb_stop_at_lines() -> None:
    text = "Züge der Linien 5 und 12 Halten bei den Linien 43 und 44."
    assert _normalise_for_translation(text) == (
        "Linien 5 und 12: Züge halten bei den Haltestellen der Linien 43 und 44."
    )

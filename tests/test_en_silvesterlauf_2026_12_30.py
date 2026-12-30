"""The Silvesterlauf of 31.12.2026 in the English feed (audit of 30.12.2026).

WL wrote "Wegen Abhaltung des Silvesterlaufs wird die Ringstraße polizeilich
gesperrt. … Linie 1: Umleitung zwischen Hintere Zollamtsstraße und …", the
feed cut the German text at "zwischen Hintere …", and the English one read
"Due to holding the New Year's Eve run, Ringstraße police is closed. …
Line 1: diversion between rear …". With the real model these rules give
"Ringstraße is closed by the police" and "between Hintere …". The model
here is a stub, so the tests check what it is shown.
"""

from __future__ import annotations

import pytest

from src import build_feed
from src.feed_build.translation_epoch import _TRANSLATION_CACHE_EPOCH

_WL = "Wiener Linien"


def _model_input(german: str) -> str:
    """What the model is shown for *german* (glossary terms resolved)."""
    glossed, glossary = build_feed._apply_domain_glossary(
        build_feed._normalise_for_translation(german), source=_WL
    )
    masked, entities = build_feed._mask_entities(glossed)
    for placeholder, english in glossary.items():
        masked = masked.replace(placeholder, f"<{english}>")
    for placeholder, surface in entities.items():
        masked = masked.replace(placeholder, f"[{surface}]")
    return masked


@pytest.mark.parametrize(
    ("german", "shown"),
    [
        (
            "Wegen Abhaltung des Silvesterlaufs wird die Ringstraße polizeilich gesperrt.",
            "die [Ringstraße] <is closed by the police>.",
        ),
        ("Die Ringstraße wird polizeilich gesperrt.", "<is closed by the police>."),
        ("Die Herrengasse ist polizeilich gesperrt.", "<closed by the police>."),
        (
            "Die Ausgänge müssen polizeilich gesperrt werden.",
            "<must be closed by the police>.",
        ),
        # The participle alone, as before.
        ("Die Ringstraße wird gesperrt.", "<is closed>."),
        (
            "Der linke Fahrstreifen wird in Fahrtrichtung stadteinwärts gesperrt.",
            "<is closed> in Fahrtrichtung stadteinwärts",
        ),
    ],
)
def test_closed_by_the_police_is_one_verb(german: str, shown: str) -> None:
    assert shown in _model_input(german)
    assert "polizeilich" not in _model_input(german)


@pytest.mark.parametrize(
    ("german", "shown"),
    [
        ("Linie 1: Umleitung zwischen Hintere …", "zwischen [Hintere] […]"),
        ("Umleitung über die Obere …", "die [Obere] […]"),
        ("Linie 13A: Umleitung über Lange…", "über [Lange][…]"),
    ],
)
def test_a_street_adjective_at_the_cut_stays_a_name(german: str, shown: str) -> None:
    assert shown in _model_input(german)


@pytest.mark.parametrize(
    "german",
    [
        # Where a sentence can begin, a capital says nothing.
        "Achtung: Neue …",
        "Umleitung. Alte …",
        # Not at the cut: the adjective is an ordinary word.
        "Große Straße gesperrt.",
        "Linie 1: Umleitung über Hintere Zollamtsstraße und …",
    ],
)
def test_other_adjectives_are_left_to_the_rules_before(german: str) -> None:
    shown = _model_input(german)
    for word in ("[Neue]", "[Alte]", "[Große]", "[Hintere]"):
        assert word not in shown


def test_the_epoch_evicts_the_old_translations() -> None:
    assert _TRANSLATION_CACHE_EPOCH >= 43


def test_the_german_cause_grouping_does_not_learn_the_phrase() -> None:
    # ``wl_causes`` reads the base glossary as WL's causes: there the phrase
    # would turn WL's cut display "Polizei" into no cause it knows.
    from src.feed_build.wl_causes import _KNOWN_CAUSES, _cause_key

    assert _cause_key("Polizei") == "polizeieinsatz"
    assert not any("polizeilich" in cause for cause in _KNOWN_CAUSES)

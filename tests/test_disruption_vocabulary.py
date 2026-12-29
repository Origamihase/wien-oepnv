"""WL's disruption vocabulary, where the model's literal reading goes wrong.

These are ordinary German compounds, so Marian renders them literally and
lands somewhere between odd and alarming. Every line below is a published
translation, counted over 314 EN texts in the feed history:

===========================  ==============================  =======
German                       English as published            Items
===========================  ==============================  =======
Schadhafter Zug              "Harmful train"                       4
Schadhafter Bus              "Harmful bus"                         3
Schadhafter PKW              "Harmful car"                         2
Fremdunfall                  "Foreign accident"                    9
Falschparker                 "False Parker" / "wrong parker"       7
Verunreinigung               "Impurity" / "contamination"          4
Wasserrohrgebrechen          "Water pipe fractures"                2
Klapprampensperre            "Folding ramp lock"                   3
Verkehrsstörung              "Traffic disturbance"                 2
===========================  ==============================  =======

"Harmful train" is the worst of them: it tells an English reader the train
is dangerous rather than broken. ``Fremdunfall`` is WL's term for an
accident caused from outside the network, and "Foreign accident" reads as
one that happened abroad. ``Falschparker`` is a vehicle parked in the way;
"False Parker" reads as somebody's surname. ``Klapprampensperre`` means the
wheelchair ramps cannot be extended, which "lock" does not convey — and
that one matters to the readers least able to work around it.

Two of these already had half their family in the glossary:
``Schadhaftes Fahrzeug`` and ``Schadhafter LKW`` were covered while
``Zug``/``Bus``/``PKW`` were not, and ``Betriebsstörung`` → "service
disruption" was covered while ``Verkehrsstörung`` was not. The additions
follow the established inflection and wording rather than inventing a
second convention.

``Klapprampen`` on its own is deliberately NOT a glossary key: the model
already renders it as "folding ramps" in running prose, and only the
compound ``Klapprampensperre`` was breaking.
"""

from __future__ import annotations

import pytest

from src import build_feed
from src.build_feed import (
    _apply_domain_glossary,
    _capitalise_glossary_after_stop,
    _fix_glossary_articles,
    _normalise_for_translation,
    _unmask_entities,
)
from src.feed.glossary import _GLOSSARY_ADJECTIVES, _GLOSSARY_BASE
from src.feed_build.wl_causes import _cause_key


def _glossed(text: str) -> str:
    masked, mapping = _apply_domain_glossary(_normalise_for_translation(text))
    return _unmask_entities(masked, mapping)


@pytest.mark.parametrize(
    ("german", "english", "was_published_as"),
    [
        ("Schadhafter Zug", "defective train", "Harmful train"),
        ("Schadhafter Bus", "defective bus", "Harmful bus"),
        ("Schadhafter PKW", "defective car", "Harmful car"),
        ("Fremdunfall", "third-party accident", "Foreign accident"),
        ("Falschparker", "illegally parked vehicle", "False Parker"),
        ("Verunreinigung", "contamination", "Impurity"),
        ("Wasserrohrgebrechen", "burst water pipe", "Water pipe fractures"),
        ("Klapprampensperre", "folding ramps out of service", "Folding ramp lock"),
        ("Verkehrsstörung", "traffic disruption", "Traffic disturbance"),
    ],
)
def test_each_term_resolves(german: str, english: str, was_published_as: str) -> None:
    """*was_published_as* is what a subscriber actually read before this."""
    out = _glossed(german)
    assert out == english, f"{german!r} -> {out!r} (was: {was_published_as!r})"


def test_the_existing_family_members_are_untouched() -> None:
    """The additions extend a pattern; they must not shadow it.

    ``Schadhaftes Fahrzeug`` and ``Schadhafter LKW`` were already correct.
    Longest-first ordering is what keeps them that way now that more
    ``Schadhaft…`` keys share the alternation.
    """
    assert _glossed("Schadhaftes Fahrzeug") == "defective vehicle"
    assert _glossed("Schadhaftem Fahrzeug") == "defective vehicle"
    assert _glossed("Schadhafter LKW") == "defective truck"
    assert _glossed("Betriebsstörung") == "service disruption"


def test_both_inflections_resolve() -> None:
    """German case varies with the preposition, as the LKW entries show."""
    for term in ("Schadhafter Zug", "Schadhaftem Zug"):
        assert _glossed(term) == "defective train", term


@pytest.mark.parametrize("ending", ["e", "er", "es", "em", "en"])
def test_the_adjective_is_glossed_in_front_of_any_noun(ending: str) -> None:
    """"Fahrtbehinderung Schadhafter Signalanlage" read "Harmful signal system"."""
    assert _glossed(f"Schadhaft{ending} Signalanlage") == "defective Signalanlage"
    assert _glossed(f"ein schadhaft{ending} Aufzug") == "ein defective Aufzug"


@pytest.mark.parametrize(
    ("german", "english", "was_published_as"),
    [
        # The 180-character cut right behind the adjective: U4, 30.10.2026,
        # and 48A, 03.06.2026.
        ("Voraussichtlich bis 07:50 Uhr. Grund: Schadhaftes …", "Reason: defective …", "Reason: Harmful …"),
        ("Voraussichtliche Dauer: 13:20 Uhr. Grund: Fremder …", "Reason: third-party …", "Reason: foreign …"),
        # Not published, what the model makes of them.
        ("Fahrtbehinderung wegen fremdem …", "service obstruction due to third-party …", "due to foreign …"),
        ("Fahrtbehinderung wegen fremden …", "service obstruction due to third-party …", "due to foreign …"),
        # Uncut, WL's genitive of the same cause (cache, 2026).
        (
            "Fahrtbehinderung wegen fremden Verkehrsunfalls",
            "service obstruction due to third-party traffic accident",
            "due to foreign traffic accident",
        ),
        ("durch einen fremden Verkehrsunfall", "durch einen third-party traffic accident", "a strange traffic accident"),
    ],
)
def test_a_cause_cut_behind_its_adjective(german: str, english: str, was_published_as: str) -> None:
    out = _glossed(german)
    assert out.endswith(english), f"{german!r} -> {out!r} (was: {was_published_as!r})"


def test_a_stranger_is_no_third_party() -> None:
    """Without the cut "Fremder" is a person, and the model reads it rightly."""
    assert _glossed("Grund: Fremder im Gleis") == "Reason: Fremder im Gleis"
    assert "third-party" not in _glossed("Fremde Personen im Gleisbereich")


def test_the_adjective_opens_a_sentence_with_a_capital() -> None:
    text = "Line 49 is being redirected. defective overhead line. Reason: third-party …"
    assert _capitalise_glossary_after_stop(text) == (
        "Line 49 is being redirected. Defective overhead line. Reason: third-party …"
    )


@pytest.mark.parametrize(
    ("cause", "whole"),
    [
        ("Schadhaftes", "Schadhaftes Fahrzeug"),
        ("Fremder", "Fremder Verkehrsunfall"),
        ("Fremdem", "Fremder Verkehrsunfall"),
        ("fremden Verkehrsunfalls", "Fremder Verkehrsunfall"),
    ],
)
def test_an_adjective_is_no_cause_of_its_own(cause: str, whole: str) -> None:
    """In the German title the cut cause and the genitive still count as the whole one.

    ``wl_causes`` takes the base glossary for the list of WL's causes; with
    the adjectives in it, "Schadhaftes" would stand beside "Schadhaftes
    Fahrzeug" as a second cause.
    """
    assert _cause_key(cause) == _cause_key(whole)
    assert _GLOSSARY_ADJECTIVES.keys().isdisjoint(_GLOSSARY_BASE)


def test_the_bare_ramps_noun_is_left_to_the_model() -> None:
    """Only the compound was broken, so only the compound is glossed.

    ``die Klapprampen der U-Bahnzüge können nicht ausgefahren werden``
    already comes back as "the folding ramps of the underground trains
    cannot be extended". Adding a key for it would pin a translation that
    was never wrong, for no gain.
    """
    assert "folding" not in _glossed("Klapprampen der U-Bahnzüge")


def test_the_compound_still_wins_over_its_prefix() -> None:
    """``Klapprampensperre`` must not be matched as ``Klapprampen`` + rest."""
    assert _glossed("Klapprampensperre am 18.09.2026").startswith(
        "folding ramps out of service"
    )


# ---------------- interaction with the article repair ----------------


@pytest.mark.parametrize(
    ("model_output", "expected"),
    [
        ("Due to an third-party accident", "Due to a third-party accident"),
        ("Due to an defective train", "Due to a defective train"),
        ("Due to an contamination", "Due to a contamination"),
        # Vowel-initial value: "an" is already right and must survive.
        ("Due to an illegally parked vehicle", "Due to an illegally parked vehicle"),
    ],
)
def test_the_new_values_reach_the_article_repair(
    model_output: str, expected: str
) -> None:
    """New glossary values inherit the a/an repair, in both directions.

    The repair keys off the substituted value, so every term added here is
    covered by it automatically — including the vowel-initial one, which it
    must leave alone.
    """
    mapping = {
        "XGLOnonceX0X": "third-party accident",
        "XGLOnonceX1X": "defective train",
        "XGLOnonceX2X": "contamination",
        "XGLOnonceX3X": "illegally parked vehicle",
    }
    assert _fix_glossary_articles(model_output, mapping) == expected


def test_the_new_values_keep_the_letter_rule_safe() -> None:
    """The article repair's precondition, re-checked after the additions.

    ``test_every_glossary_value_is_safe_for_the_letter_rule`` guards the
    whole glossary; this states plainly that the terms added here were
    chosen with that constraint in mind rather than tripping over it later.
    """
    for value in (
        "defective train",
        "defective bus",
        "defective car",
        "third-party accident",
        "illegally parked vehicle",
        "contamination",
        "burst water pipe",
        "folding ramps out of service",
        "traffic disruption",
    ):
        first = value[0].lower()
        assert first != "h", value
        assert not value.lower().startswith(("one", "eu")), value


def test_translation_cache_epoch_was_bumped() -> None:
    """31 published items carry one of these, all cached as successes.

    "Harmful train" is wrong without being German, so neither the
    Sticky-German guard nor the entity guard would ever evict it.
    """
    assert build_feed._TRANSLATION_CACHE_EPOCH >= 12
    # "Reason: Harmful …" at the cut (``_GLOSSARY_ADJECTIVES``).
    assert build_feed._TRANSLATION_CACHE_EPOCH >= 42


@pytest.mark.parametrize(
    ("german", "english", "model_said"),
    [
        # The reasons WL gives a stop relocation, with the real model's
        # reading (probe 29.10.2026); the first stood in the EN feed.
        ("Grund: Verparkte Originalhaltestelle", "stop blocked by parked cars", "Parked original stop"),
        ("Grund: Spontangebrechen", "sudden pipe burst", "Spontaneous Breaking"),
        ("Grund: Rohrgebrechen", "burst pipe", "pipe fractures"),
        ("Grund: Fernkältearbeiten", "district cooling works", "Refrigeration"),
        ("Grund: Dachgeschossausbau", "loft conversion", "Attic development"),
        ("Grund: Kabelarbeiten", "cable works", "Cable works"),
        ("Grund: Straßenbau", "roadworks", "Road construction"),
    ],
)
def test_relocation_reasons_resolve(german: str, english: str, model_said: str) -> None:
    assert _glossed(german).endswith(english)


def test_a_relocation_reason_inside_a_longer_compound_is_left_alone() -> None:
    """``Gleisbau`` must not take the front of ``Gleisbauarbeiten``."""
    assert _glossed("Grund: Gleisbauarbeiten").endswith("track construction works")
    assert "Hausbaustelle" in _glossed("Die Hausbaustelle")

"""English feed: "Umleitung über Linie 9" is a diversion via line 9, not over it.

For a German "über" that names the way the model writes "via" or "over", from
one input to the next. ``_route_via`` sets "via" behind the model where the
German names a way and keeps the model's "over" everywhere else. The English
answers are what the real model wrote for these sentences on 28.12.2026, unless
a comment says otherwise.
"""

from __future__ import annotations

import re
from typing import Any

import pytest

from src.feed_build.line_routes import _mask_line_routes
from src.feed_build.masking import _mask_entities
from src.feed_build.model_pass import _model_pass
from src.feed_build.placeholders import _apply_domain_glossary, _to_short_placeholders
from src.feed_build.pretranslate import _normalise_for_translation


def _published(german: str, answer: str) -> str:
    """What the feed shows for *german* when the model answers *answer*.

    The model copies placeholders, so every shielded word of *answer* goes
    back to its placeholder first.
    """
    glossed, terms = _apply_domain_glossary(
        _normalise_for_translation(german), source="Wiener Linien", category="Störung"
    )
    masked, names = _mask_entities(_mask_line_routes(glossed, terms))
    mapping = {**terms, **names}
    for placeholder, surface in sorted(mapping.items(), key=lambda item: -len(item[1])):
        answer = re.sub(rf"(?<!\w){re.escape(surface)}(?!\w)", placeholder, answer)

    def _pipe(_text: str, **_kw: Any) -> list[dict[str, str]]:
        return [{"translation_text": _to_short_placeholders(answer)}]

    english, _retry = _model_pass(_pipe, masked, mapping, "x", None, german)
    assert english is not None, (masked, answer)
    return english


@pytest.mark.parametrize(
    ("german", "answer", "expected"),
    [
        # Lines, with and without the noun, in WL's spellings.
        ("Umleitung bis Gersthof über Linien 42 und 9!", "diversion to Gersthof over lines 42 and 9!",
         "diversion to Gersthof via lines 42 and 9!"),
        ("Umleitung über die Linien 42 und 9.", "diversion over the lines 42 and 9.", "diversion via lines 42 and 9."),
        ("Umleitung bis Schwedenplatz über Linie 1", "diversion to Schwedenplatz over line 1",
         "diversion to Schwedenplatz via line 1"),
        ("Falschparker Umleitung über 18+71", "illegally parked vehicle diversion over 18+71",
         "illegally parked vehicle diversion via 18+71"),
        ("Umleitung bis Währinger Straße über 9 und 42", "diversion to Währinger Straße over 9 and 42",
         "diversion to Währinger Straße via 9 and 42"),
        ("Verkehrsunfall Umleitung über O und D", "traffic accident diversion over O and D",
         "traffic accident diversion via O and D"),
        ("Fremdunfall Umleitung über Linien18 und 71", "third-party accident diversion over lines18 and 71",
         "third-party accident diversion via lines18 and 71"),
        ("Schadhafter Zug Umleitung über 5 und O", "defective train diversion over 5 and O",
         "defective train diversion via 5 and O"),
        ("Umleitung über Li. 71+18.", "diversion over line 71+18.", "diversion via line 71+18."),
        ("Umleitung über 9, 42 und 5", "diversion over 9, 42 and 5", "diversion via 9, 42 and 5"),
        # Stops and streets, more than one in a sentence.
        ("Umleitung in Richtung Reumannplatz: Wende über Börse und Umleitung bis Resselgasse über Schwedenplatz.",
         "diversion towards Reumannplatz: Turn over Börse and diversion to Resselgasse over Schwedenplatz.",
         "diversion towards Reumannplatz: Turn via Börse and diversion to Resselgasse via Schwedenplatz."),
        ("Verkehrsunfall: Umleitung über den Franz Josefs Kai bis Börse.",
         "traffic accident: diversion over the Franz Josefs Kai to Börse.",
         "traffic accident: diversion via the Franz Josefs Kai to Börse."),
        ("S80: Züge über Stadlau.", "S80: Trains over Stadlau.", "S80: Trains via Stadlau."),
        # A word the masker does not know and the model kept.
        ("Bauarbeiten, Umleitung über A23", "construction works, diversion over A23",
         "construction works, diversion via A23"),
        ("Polizeieinsatz Umleitung bis Schwarzenbergplatz über Kai",
         "police operation diversion to Schwarzenbergplatz over Kai",
         "police operation diversion to Schwarzenbergplatz via Kai"),
        # The route phrase and the other terms of the glossary.
        ("Umleitung in beiden Richtungen zwischen Dornbach und Johann-Nepomuk-Berger-Platz über die Strecke der "
         "Linien 43 und 9.",
         "diversion in both directions between Dornbach and Johann-Nepomuk-Berger-Platz over the route of lines 43 and 9.",
         "diversion in both directions between Dornbach and Johann-Nepomuk-Berger-Platz via the route of lines 43 and 9."),
        # One name is the way, another is gone beyond.
        ("Umleitung über Gürtel. Sie gilt über den Karlsplatz hinaus.",
         "diversion over Gürtel. It applies beyond the Karlsplatz.",
         "diversion via Gürtel. It applies beyond Karlsplatz."),
        # The model wrote "via" for these two.
        ("Die Busse fahren über die Hauptfahrbahn.", "The buses run over the main carriageway.",
         "The buses run via the main carriageway."),
        ("Über Stadlau umgeleitet.", "Over Stadlau redirected.", "Via Stadlau redirected."),
    ],
)
def test_the_way_is_via(german: str, answer: str, expected: str) -> None:
    assert _published(german, answer) == expected


@pytest.mark.parametrize(
    "german, answer",
    [
        # An amount.
        ("Die Verspätung beträgt über 20 Minuten.", "The delay is over 20 minutes."),
        ("Die Störung dauert bereits über 2 Stunden.", "The disturbance already lasts over 2 hours."),
        ("Über 30 Fahrten der Linie 49 entfallen.", "Over 30 journeys of line 49 are omitted."),
        ("Der Weg ist über 2,5 km lang.", "The path is over 2.5 km long."),
        ("Verspätungen über 20 und mehr Minuten.", "delays over 20 and more minutes."),
        ("Verspätungen über 20min.", "delays over 20min."),
        ("Verspätung über 5-10 Minuten.", "delay over 5-10 minutes."),
        ("Der Weg ist über 200m lang.", "The path is over 200m long."),
        # A stretch of time.
        ("Betrieb über das Wochenende eingeschränkt.", "Operation limited over the weekend."),
        ("Sperre über Weihnachten.", "closure over Christmas."),
        # Above.
        ("Arbeiten über der Linie U4.", "Work over line U4."),
        # The model wrote "via the 24.12.2026" and "beyond".
        ("Die Sperre gilt über den 24.12.2026.", "The closure applies over 24.12.2026."),
        ("Betrieb über Baumgarten hinaus.", "Operation over Baumgarten."),
        ("Betrieb über den Karlsplatz U hinaus.", "Operation over Karlsplatz U."),
        # A bridge (its "the" in front of the street is dropped by another repair).
        ("Die Brücke über die Triester Straße wird saniert.", "The bridge over Triester Straße will be renovated."),
        ("Die Brücke der Linie U6 über die Heiligenstädter Straße wird saniert.",
         "The bridge of the U6 line over Heiligenstädter Straße will be renovated."),
        ("Die Fußgängerbrücke über die Triester Straße ist gesperrt.",
         "Fußgängerbrücke over Triester Straße is closed."),
        ("Der Übergang über den Gürtel ist gesperrt.", "The transition over the Gürtel is closed."),
        # A word the model translated, and a bridge the trains do run over.
        ("Die Züge fahren über die Brücke.", "The trains run over the bridge."),
        ("Sperre über die gesamte Länge der Gudrunstraße.", "closure over the entire length of Gudrunstraße."),
        # One name in both senses.
        ("Umleitung über Gürtel. Die Brücke über den Gürtel ist gesperrt.",
         "diversion over Gürtel. The bridge over the Gürtel is closed."),
        # No "über" in the German (the model wrote "to").
        ("Umleitung zum Gürtel.", "diversion over Gürtel."),
    ],
)
def test_every_other_over_stays(german: str, answer: str) -> None:
    assert _published(german, answer) == answer


@pytest.mark.parametrize("word", ["April", "August", "September", "November", "Advent", "Halloween"])
def test_a_time_with_the_same_name_in_both_languages_is_no_way(word: str) -> None:
    # The model wrote "over Halloween", and "on" or "about" for the others it was asked.
    assert _published(f"Umleitung über {word}.", f"diversion over {word}.") == f"diversion over {word}."


@pytest.mark.parametrize(
    "german",
    [
        "Umleitung ab Marienbrücke über Linie 1",
        "Umleitung ab Am Heumarkt # Große Ungarbrücke über Linie 1",
        "Betrieb ab Marienbrücke über Linie 1",
        "Umleitung zwischen Friedensgasse und Stadionbrücke über Linie 1",
        "Umleitung ab Börse – Marienbrücke über Linie 1",
    ],
)
def test_a_bridge_on_the_route_is_a_stop_of_it(german: str) -> None:
    english = german
    for word, translated in (
        ("Umleitung", "diversion"), ("Betrieb ab", "service from"), ("ab ", "from "),
        ("zwischen", "between"), (" und ", " and "), ("über Linie", "over line"),
    ):
        english = english.replace(word, translated)
    assert _published(german, english) == english.replace("over line 1", "via line 1")

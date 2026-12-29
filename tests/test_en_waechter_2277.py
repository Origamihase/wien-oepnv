"""English feed: "Bhf. Favoriten" is a name, "die U6 von Floridsdorf" starts there (issue #2277).

The KI-Wächter of 23.12.2026 found "Service only to Bhf. Favorites" (WL's
depot, which the directory calls "Betriebshof Favoriten") and "with the U6 of
Floridsdorf" for "mit der U6 von Floridsdorf".
"""

from __future__ import annotations

from typing import Any

import pytest

from src import build_feed
from src.feed_build.masking import _mask_entities, _unmask_entities
from src.feed_build.origin_en import _origin_as_ab
from src.feed_build.placeholders import _apply_domain_glossary
from src.feed_build.pretranslate import _normalise_for_translation
from tests._conftest.build_feed_bindings import setattr_all

_DEPOTS = (
    "Brigittenau", "Favoriten", "Floridsdorf", "Gürtel", "Hernals",
    "Kagran", "Ottakring", "Rudolfsheim", "Simmering", "Speising",
)


def _model_sees(text: str) -> str:
    """*text* as the masker leaves it, every shielded name as ``□``."""
    masked, mapping = _mask_entities(text)
    assert _unmask_entities(masked, mapping) == text
    for placeholder in mapping:
        masked = masked.replace(placeholder, "□")
    return masked


@pytest.mark.parametrize("depot", _DEPOTS)
@pytest.mark.parametrize("noun", ["Bhf. ", "Bhf ", "Bhf.", "Betriebsbahnhof "])
def test_a_depot_is_one_name_with_its_noun(noun: str, depot: str) -> None:
    text = f"Betrieb nur bis {noun}{depot}."
    assert _model_sees(text) == "Betrieb nur bis □."
    assert f"{noun}{depot}" in _mask_entities(text)[1].values()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Betrieb nur bis Penzinger Straße/ Bhf. Rudolfsheim", "Betrieb nur bis □/ □"),
        ("Fahrtbehinderung Richtung Bhf. Favoriten", "Fahrtbehinderung Richtung □"),
        ("Fahrtbehinderung Richtung Betriebsbahnhof Favoriten", "Fahrtbehinderung Richtung □"),
        ("Umleitung ab Bhf. Neu-Leopoldauer Straße", "Umleitung ab □"),
        ("Fahrtbehinderung in Richtung Wattgasse, Betriebsbahnhof Hernals", "Fahrtbehinderung in Richtung □, □"),
        # The same name with and without its noun: two names, both whole.
        ("Betrieb nur bis Bhf. Hernals, Umleitung über Hernals.", "Betrieb nur bis □, Umleitung über □."),
    ],
)
def test_the_noun_joins_its_name_wherever_it_stands(text: str, expected: str) -> None:
    assert _model_sees(text) == expected


@pytest.mark.parametrize("lead", ["bis", "ab", "nach", "von", "vom", "zum", "zwischen", "und", "über", "Richtung"])
def test_the_name_behind_a_written_out_bahnhof_is_shielded(lead: str) -> None:
    assert _model_sees(f"Weiterfahrt {lead} Bahnhof Rudolfsheim.") == f"Weiterfahrt {lead} Bahnhof □."


def test_the_glossary_may_have_taken_the_preposition() -> None:
    text = "Betrieb ab Bahnhof Rudolfsheim"
    glossed, terms = _apply_domain_glossary(text, source="Wiener Linien", category="Störung")
    assert "Betrieb ab" not in glossed
    masked, names = _mask_entities(glossed)
    assert list(names.values()) == ["Rudolfsheim"]
    assert _unmask_entities(masked, {**terms, **names}) == "service from Bahnhof Rudolfsheim"


@pytest.mark.parametrize(
    "text", ["Polizeieinsatz am Bahnhof Favoriten", "Umleitung über Verteilerkreis Favoriten", "Stromstörung in Favoriten"]
)
def test_the_district_favoriten_is_a_name_wherever_it_stands(text: str) -> None:
    assert _model_sees(text) == text.replace("Favoriten", "□")


@pytest.mark.parametrize(
    "text",
    [
        # What stands behind the noun is no name.
        "Betrieb ab Bhf. Richtung Süden",
        "Weiterfahrt ab Bahnhof Richtung Zentrum",
        "Abfahrt ab Bahnhof Gleis A",
        "Falschparker im Haltestellenbereich, Bhf. S.",
        "Ersatzverkehr ab Bhf. St. Beispiel",
        # Running text, and ÖBB's order with the name in front.
        "Wegen Bauarbeiten am Bahnhof Kurzführung der Linie 6",
        "Aus diesem Grund Bahnhof Sperre",
        "Von 08:00 bis 10:00 Uhr können in Tullnerfeld Bahnhof Zugfahrten entfallen",
        "Umleitung über den Bahnhofplatz",
    ],
)
def test_a_word_behind_the_noun_that_is_no_name_stays_with_the_model(text: str) -> None:
    masked, mapping = _mask_entities(text)
    no_names = ("Bhf", "Richtung", "Gleis", "St", "Kurzführung", "Sperre", "Zugfahrten")
    assert not {value for value in mapping.values() if value.startswith(no_names)}
    assert _unmask_entities(masked, mapping) == text


def test_the_u6_of_the_finding_starts_in_floridsdorf() -> None:
    text = "Sie erreichen die Station Neue Donau mit der U6 von Floridsdorf."
    assert _normalise_for_translation(text) == "Sie erreichen die Station Neue Donau mit der U6 ab Floridsdorf."


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Die Züge von Floridsdorf fahren unregelmäßig.", "Die Züge ab Floridsdorf fahren unregelmäßig."),
        ("Der letzte Zug von Floridsdorf fährt um 00:30 Uhr.", "Der letzte Zug ab Floridsdorf fährt um 00:30 Uhr."),
        ("Bitte die Züge und Zügen von Kagran.", "Bitte die Züge und Zügen ab Kagran."),
        ("Mit der S-Bahn von Wien Meidling.", "Mit der S-Bahn ab Wien Meidling."),
        ("Mit der Badner Bahn von Schedifkaplatz.", "Mit der Badner Bahn ab Schedifkaplatz."),
        ("Die WLB von Schedifkaplatz.", "Die WLB ab Schedifkaplatz."),
        ("Die S45 von Handelskai fährt.", "Die S45 ab Handelskai fährt."),
        ("Die S 45 von Handelskai fährt.", "Die S 45 ab Handelskai fährt."),
        ("Der REX1 von Wien Westbahnhof fährt.", "Der REX1 ab Wien Westbahnhof fährt."),
        ("Die Linie D von Nußdorf wird umgeleitet.", "Die Linie D ab Nußdorf wird umgeleitet."),
        ("Die 10A von Niederhofstraße fährt.", "Die 10A ab Niederhofstraße fährt."),
        ("Der N25 von Kagran fährt.", "Der N25 ab Kagran fährt."),
        ("Der Ersatzbus vom Praterstern hält hier.", "Der Ersatzbus ab Praterstern hält hier."),
        ("Schienenersatzverkehr mit Bussen von Kagran.", "Schienenersatzverkehr mit Bussen ab Kagran."),
        ("Auf der Zufahrt vom Handelskai ist eine Spur frei.", "Auf der Zufahrt ab Handelskai ist eine Spur frei."),
        ("Verkehr von der Triester Straße wird umgeleitet.", "Verkehr ab der Triester Straße wird umgeleitet."),
        ("Der Verkehr vom Gürtel wird umgeleitet.", "Der Verkehr ab Gürtel wird umgeleitet."),
        ("Die Züge von St.Pölten Hbf fahren.", "Die Züge ab St.Pölten Hbf fahren."),
        ("Die Fahrten von Kagran entfallen.", "Die Fahrten ab Kagran entfallen."),
        # A depot is a name with its noun.
        ("Die Linie D vom Betriebsbahnhof Favoriten fährt.", "Die Linie D ab Betriebsbahnhof Favoriten fährt."),
        ("Die Linie D von Bhf. Favoriten fährt.", "Die Linie D ab Bhf. Favoriten fährt."),
        # The destination of another sentence says nothing about this one.
        ("Züge von Floridsdorf fahren. Weiter bis Handelskai.", "Züge ab Floridsdorf fahren. Weiter bis Handelskai."),
    ],
)
def test_what_runs_from_a_place_is_written_with_ab(text: str, expected: str) -> None:
    assert _origin_as_ab(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        # The destination or the verb already make the origin clear.
        "Die Züge von Floridsdorf bis Handelskai fahren unregelmäßig.",
        "Die Züge von Floridsdorf nach Siebenhirten fahren.",
        "Die U6 von Floridsdorf aus.",
        "Die U6 von Floridsdorf S U aus.",
        "Die U6 von Floridsdorf her.",
        "Die U6 von Bhf. Favoriten aus.",
        "Die Station Stadion ist über die U2 von der Haltestelle Donaumarina U erreichbar.",
        "Die U6 von Floridsdorf kommend endet dort.",
        "Verkehr von der Reinprechtsdorfer Straße bzw. Wiedner Hauptstraße kommend.",
        "Zugfahrten von Floridsdorf über St. Pölten nach Linz entfallen.",
        # Nothing that runs, so the place may own it.
        "Der Aufzug von Floridsdorf ist gesperrt.",
        "Die Station von Floridsdorf ist gesperrt.",
        "Die Umleitung von Floridsdorf ist aufgehoben.",
        # No place behind "von".
        "Busse von Wiener Linien und ÖBB fahren.",
        "Züge von Montag an wieder im Takt.",
        "Die Fahrt von 10 Minuten entfällt.",
        "Die Zufahrt von Süden ist gesperrt.",
        "Linie 5 von zwei Störungen betroffen.",
    ],
)
def test_every_other_von_stays(text: str) -> None:
    assert _origin_as_ab(text) == text


def test_the_sentence_cached_with_of_is_translated_again(monkeypatch: pytest.MonkeyPatch) -> None:
    # The German text has not changed, so only the epoch drops the old translation.
    def _from(text: str, **_kw: Any) -> list[dict[str, str]]:
        return [{"translation_text": text.replace("Die Züge ab", "The trains from").replace("fahren", "run")}]

    setattr_all(monkeypatch, build_feed, "_get_translation_pipeline", lambda: _from)
    german = "Die Züge von Floridsdorf fahren."
    base = build_feed.FormattedContent(
        guid="g",
        link="https://example.invalid/",
        title_cdata="U6",
        desc_text_truncated=german,
        desc_cdata=german,
        raw_desc=german,
        title_out="U6",
        desc_html=german,
    )
    ident = "wl|U6|x"
    cached = {"title": "U6", "summary": "The trains of Floridsdorf run."}
    state: dict[str, dict[str, Any]] = {ident: {"translations": {"epoch": 38, "en": cached}}}
    out = build_feed._apply_lang_overlay(base, german, "", ident, "en", state, source="Wiener Linien", category="Hinweis")
    assert out.desc_text_truncated == "The trains from Floridsdorf run."
    assert state[ident]["translations"]["en"]["summary"] == "The trains from Floridsdorf run."

"""WL's own two-part stop names stay German in the EN feed (KI-Wächter, 2026-11-08).

"Haltestellenverlegung der Linie 68A in Richtung Laaer Berg, Nordosteingang"
read "towards Laaer Berg, northeast entrance": the directory names the stop
"Wien Kurpark Nordosteingang (WL)", WL "Laaer Berg, Kurpark Nordosteingang",
and its direction drops "Kurpark". Only "Laaer Berg" was shielded.

Since 29.12.2026 (issue #2285) the names of one part too: "über die Maurer
Lange Gasse und Rodauner Straße" read "via the Lange Gasse and Rodauner Straße
masons". The directory files the stop "Maurer Lange Gasse" under "Wien
Valentingasse (WL)", and only "Lange Gasse", a stop of its own, was shielded.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from src.feed_build import masking
from src.feed_build.masking import _mask_entities, _station_entity_names
from src.feed_build.station_name_forms import _wl_stop_names

# The entries as data/stations.json held them on 15.11.2026. The weekly
# directory refresh follows WL's own data: on 22.11.2026 the stop
# "Laaer Berg, Kurpark Nordosteingang" left it, and the two tests that read
# the live directory turned red. The tests check how the masker treats a
# directory entry, so they bring their own directory.
_DIRECTORY: list[dict[str, Any]] = [
    {
        "name": "Wien Kurpark Nordosteingang (WL)",
        "in_vienna": True,
        "aliases": ["Wien Kurpark Nordosteingang (WL)"],
        "wl_stops": [{"stop_id": "4836", "name": "Laaer Berg, Kurpark Nordosteingang"}],
    },
    {
        "name": "Wien Atzgersdorf Friedhof (WL)",
        "in_vienna": True,
        "aliases": ["Wien Atzgersdorf Friedhof (WL)"],
        "wl_stops": [{"stop_id": "1811", "name": "Atzgersdorf, Friedhof"}],
    },
    {
        "name": "Wien Liesing Feuerwache (WL)",
        "in_vienna": True,
        "aliases": ["Wien Liesing Feuerwache (WL)"],
        "wl_stops": [
            {"stop_id": "1816", "name": "Liesing, Feuerwache"},
            {"stop_id": "1822", "name": "Liesing-Feuerwache"},
        ],
    },
    {
        "name": "Wien Valentingasse (WL)",
        "in_vienna": True,
        "aliases": ["Wien Valentingasse (WL)"],
        "wl_stops": [{"stop_id": "3416", "name": "Maurer Lange Gasse"}],
    },
    {
        "name": "Wien Lange Gasse (WL)",
        "in_vienna": True,
        "aliases": ["Wien Lange Gasse (WL)"],
        "wl_stops": [{"stop_id": "732", "name": "Lange Gasse"}],
    },
    {
        "name": "Wien Messe-Prater (WL)",
        "in_vienna": True,
        "aliases": ["Wien Messe-Prater (WL)"],
        "wl_stops": [{"stop_id": "860", "name": "Messe"}, {"stop_id": "9001", "name": "Pfarrgasse"}],
    },
    {
        "name": "Baden Josefsplatz",
        "in_vienna": False,
        "aliases": [],
        "wl_stops": [{"stop_id": "3501", "name": "Baden Viadukt"}],
    },
]

_CACHED = (
    masking._station_entity_names,
    masking._station_entity_pattern,
    masking._declined_station_names,
    masking._declined_station_pattern,
)


def _clear_caches() -> None:
    for cached in _CACHED:
        cached.cache_clear()


@pytest.fixture(autouse=True)
def _fixed_directory(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr("src.utils.stations._station_entries", lambda: _DIRECTORY)
    _clear_caches()
    yield
    _clear_caches()


def _shielded(text: str) -> list[str]:
    return sorted(_mask_entities(text)[1].values())


def test_the_68a_direction_is_shielded_whole() -> None:
    text = "Haltestellenverlegung der Linie 68A in Richtung Laaer Berg, Nordosteingang."
    assert "Laaer Berg, Nordosteingang" in _shielded(text)


def test_wl_names_of_the_directory_are_shielded() -> None:
    names = set(_station_entity_names())
    assert {"Laaer Berg, Kurpark Nordosteingang", "Atzgersdorf, Friedhof", "Liesing, Feuerwache"} <= names


def test_the_short_form_keeps_its_place_in_front() -> None:
    # "Nordosteingang" or "Friedhof" alone is running text, not a name.
    assert _shielded("Der Friedhof ist geöffnet.") == []
    assert _shielded("Der Nordosteingang ist gesperrt.") == []


def test_markers_give_no_form_of_their_own() -> None:
    entry = {
        "wl_stops": [
            {"name": "Oper, Karlsplatz →"},
            {"name": "Parlament, U Volkstheater (Bedarfs-Hst.)"},
            {"name": "A, Bahnstraße"},
            {"name": "Schwechat, BHF S"},
        ]
    }
    assert _wl_stop_names(entry) == {
        "Oper, Karlsplatz",
        "Schwechat, BHF S",
        # As the feed shows it.
        "Schwechat, BHF",
        "Parlament, U Volkstheater",
        "Parlament, Volkstheater",
    }


def test_a_stop_filed_under_another_one_is_shielded_whole() -> None:
    text = "Die Linie 60A wird über die Maurer Lange Gasse und Rodauner Straße umgeleitet."
    shielded = _shielded(text)
    assert "Maurer Lange Gasse" in shielded
    assert "Lange Gasse" not in shielded


def test_a_wl_stop_outside_vienna_is_shielded() -> None:
    # The Badner Bahn runs to Baden; 38 WL stops lie outside Vienna.
    assert _shielded("Betrieb nur bis Baden Viadukt.") == ["Baden Viadukt"]


def test_an_adjective_in_front_of_a_stop_belongs_to_a_street() -> None:
    # "Pfarrgasse" is a stop in Liesing, "Große Pfarrgasse" a street in the 2nd
    # district: the model saw "Große" alone and wrote "Large Pfarrgasse".
    assert _shielded("Falschparker im Bereich Große Pfarrgasse.") == ["Große Pfarrgasse"]
    assert _shielded("Umleitung über Kleine Pfarrgasse und Pfarrgasse.") == ["Kleine Pfarrgasse", "Pfarrgasse"]


def test_any_other_word_in_front_of_a_stop_stays_running_text() -> None:
    assert _shielded("Falschparker im Haltestellenbereich Messe.") == ["Messe"]
    assert _shielded("Große Messe, Betrieb ab Station Pfarrgasse.") == ["Messe", "Pfarrgasse"]
    # Not every word on "-er" is a place's adjective.
    assert _shielded("Bis Ende Oktober Pfarrgasse gesperrt.") == ["Pfarrgasse"]


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        ("Amongasse", "Amongasse"),
        # The feed's form, without WL's marker (operator decision 2026-11-04).
        ("Westbahnhof S U", "Westbahnhof"),
        ("Ottakring SU", "Ottakring"),
        ("Messe ←→", "Messe"),
    ],
)
def test_a_one_part_name_counts_as_the_feed_shows_it(written: str, shown: str) -> None:
    assert _wl_stop_names({"wl_stops": [{"name": written}]}) == {shown}


@pytest.mark.parametrize(
    "written",
    [
        # A platform or a gate: the digit is the line's or the gate's.
        "Kagran U 26A",
        "Zentralfriedhof 2.Tor",
        "Abstellplatz der Linie 74A",
        # Two names, each shielded on its own.
        "Kagraner Platz/Wagramer Straße",
        # "Bahnhof" stays translatable (operator decision 2026-10-16).
        "Bahnhof Heiligenstadt",
        "Bhf. Liesing",
        # Too short to be told from a word of running text.
        "Oed",
    ],
)
def test_what_is_no_name_of_one_part_gives_no_form(written: str) -> None:
    assert _wl_stop_names({"wl_stops": [{"name": written}]}) == set()

"""WL's own two-part stop names stay German in the EN feed (KI-Wächter, 2026-11-08).

"Haltestellenverlegung der Linie 68A in Richtung Laaer Berg, Nordosteingang"
read "towards Laaer Berg, northeast entrance": the directory names the stop
"Wien Kurpark Nordosteingang (WL)", WL "Laaer Berg, Kurpark Nordosteingang",
and its direction drops "Kurpark". Only "Laaer Berg" was shielded.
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


def test_markers_and_one_part_names_give_no_form() -> None:
    entry = {
        "wl_stops": [
            {"name": "Oper, Karlsplatz →"},
            {"name": "Parlament, U Volkstheater (Bedarfs-Hst.)"},
            {"name": "Amongasse"},
            {"name": "A, Bahnstraße"},
        ]
    }
    assert _wl_stop_names(entry) == {
        "Oper, Karlsplatz",
        "Parlament, U Volkstheater",
        "Parlament, Volkstheater",
    }

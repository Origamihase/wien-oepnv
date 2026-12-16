"""English feed: WL shorthand without its period and stop names in another spelling (issue #2260).

The KI-Wächter of 11.12.2026 found "No service zw Hietzing and Hütteldorf"
and "between the stations Kaisermühle V.I.C. and Donauinsel": WL wrote
"zw" without its period, and "Kaisermühlen V.I.C." for the directory's
"Kaisermühlen, VIC", which the masker did not know.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

import pytest

from src.feed_build import masking
from src.feed_build.masking import _mask_entities
from src.feed_build.pretranslate import _normalise_for_translation
from src.feed_build.station_name_forms import station_name_pattern

_DIRECTORY: list[dict[str, Any]] = [
    {"name": "Wien Kaisermühlen, VIC (WL)", "in_vienna": True, "aliases": []},
    {"name": "Wien Julius-Raab-Platz (WL)", "in_vienna": True, "aliases": []},
    {"name": "Wien Zentralfriedhof 3.Tor (WL)", "in_vienna": True, "aliases": []},
    {"name": "Wien Laaer Berg (WL)", "in_vienna": True, "aliases": []},
    {"name": "Wien Donauinsel (WL)", "in_vienna": True, "aliases": []},
]
_CACHED = (
    masking._station_entity_names,
    masking._station_entity_pattern,
    masking._declined_station_names,
    masking._declined_station_pattern,
)


@pytest.fixture(autouse=True)
def _fixed_directory(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr("src.utils.stations._station_entries", lambda: _DIRECTORY)
    for cached in _CACHED:
        cached.cache_clear()
    yield
    for cached in _CACHED:
        cached.cache_clear()


def _shielded(text: str) -> list[str]:
    return sorted(_mask_entities(text)[1].values())


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Kein Betrieb zw Hietzing und Hütteldorf.", "Kein Betrieb zwischen Hietzing und Hütteldorf."),
        ("Kein Betrieb zw. Wagenwiese und Kahlenberg", "Kein Betrieb zwischen Wagenwiese und Kahlenberg"),
        ("Kein Betrieb zw.Heiligenstadt und Schottenring", "Kein Betrieb zwischen Heiligenstadt und Schottenring"),
        ("Busse halten bei Li 62 Ri Lainz", "Busse halten bei Haltestelle der Linie 62 Richtung Lainz"),
    ],
)
def test_shorthand_counts_with_and_without_its_period(text: str, expected: str) -> None:
    assert _normalise_for_translation(text) == expected


def test_words_that_only_contain_the_shorthand_stay() -> None:
    text = "Betrieb ab Wagenwiese bzw. Krapfenwaldgasse; zwei Züge"
    assert _normalise_for_translation(text) == text


@pytest.mark.parametrize(
    "spelling",
    ["Kaisermühlen, VIC", "Kaisermühlen-VIC", "Kaisermühlen,-VIC", "Kaisermühlen V.I.C.", "Kaisermühlen, V.I.C."],
)
def test_every_spelling_of_the_separators_is_the_same_name(spelling: str) -> None:
    assert re.fullmatch(station_name_pattern("Kaisermühlen, VIC"), spelling)
    text = f"Betrieb zwischen den Stationen {spelling} und Donauinsel."
    assert _shielded(text) == sorted([spelling, "Donauinsel"])


def test_hyphen_space_and_period_forms_of_a_name() -> None:
    assert _shielded("Betrieb ab Julius Raab Platz") == ["Julius Raab Platz"]
    assert _shielded("Betrieb ab Julius -Raab-Platz") == ["Julius -Raab-Platz"]
    assert _shielded("Betrieb ab Zentralfriedhof 3. Tor") == ["Zentralfriedhof 3. Tor"]


def test_a_name_inside_a_longer_hyphenated_name_is_not_cut_out() -> None:
    # "Laaer Berg" is a stop, "Laaer-Berg-Straße" a street the street pass shields whole.
    assert _shielded("Unfall im Bereich Laaer-Berg-Straße / Kennergasse.") == ["Kennergasse", "Laaer-Berg-Straße"]


def test_running_text_needs_every_word_of_a_name() -> None:
    # Neither half of "Kaisermühlen, VIC" alone is that name.
    assert _shielded("Das VIC ist gesperrt.") == []
    assert _shielded("Die Kaisermühlen bleiben trocken.") == []

"""WL's "Bahnhof X" for a station of its directory reads "X", as WL's timetable names it (2026-12-08).

The English feed read "11A Station Heiligenstadt – Sturgasse" (05.12.2026,
KI-Wächter, issue #2255). WL's stop directory lists "Bhf. Heiligenstadt",
its timetable "Heiligenstadt"; operator decision 2026-12-08: names are not
translated, and both feeds use the timetable's name.
"""

from __future__ import annotations

import pytest

from src.feed_build.wl_station_names import plain_station_names, station_name_forms


def test_only_a_directory_station_the_timetable_knows_counts() -> None:
    directory = ["Bhf. Heiligenstadt", "Bhf. Meidling, Schedifkaplatz", "Bahnhofstraße", "Bhf. Nirgendwo"]
    timetable = {"Heiligenstadt", "Meidling", "Bahnhofstraße"}
    assert station_name_forms(directory, timetable) == {"Heiligenstadt", "Meidling"}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Betrieb nur: 11A Bahnhof Heiligenstadt – Sturgasse.", "Betrieb nur: 11A Heiligenstadt – Sturgasse."),
        ("Betrieb nur zwischen Bhf. Heiligenstadt S U und Sievering", "Betrieb nur zwischen Heiligenstadt S U und Sievering"),
        ("in Richtung Bahnhof Meidling S U, Schedifkaplatz", "in Richtung Meidling S U, Schedifkaplatz"),
        ("Bhf Hütteldorf", "Hütteldorf"),
    ],
)
def test_the_station_reads_as_the_timetable_names_it(text: str, expected: str) -> None:
    assert plain_station_names(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Kurzführung bis Bahnhof Hernals",  # a depot, no "Bhf." of the directory
        "Betriebsbahnhof Rudolfsheim",
        "Busse halten Bahnhofstraße 3",
        "Bahnhof Heiligenstädter Straße",
    ],
)
def test_depots_and_streets_stay(text: str) -> None:
    assert plain_station_names(text) == text


def test_the_post_filter_writes_title_and_text_so() -> None:
    from src.feed_build.cache_filters import _post_filter_wl

    (item,) = _post_filter_wl([{
        "source": "Wiener Linien",
        "category": "Störung",
        "title": "18/11A: Schadhafter PKW",
        "description": "Betrieb nur: 11A Bahnhof Heiligenstadt – Sturgasse. Voraussichtlich bis 16:30 Uhr.",
    }])
    assert "Bahnhof" not in str(item["description"])
    assert "11A Heiligenstadt – Sturgasse" in str(item["description"])


def test_a_notice_in_html_counts_too() -> None:
    text = "<strong>Linie 47B in Richtung Bahnhof H&uuml;tteldorf S U:</strong><br />Umleitung"
    assert plain_station_names(text) == "<strong>Linie 47B in Richtung H&uuml;tteldorf S U:</strong><br />Umleitung"

"""Stops show without Wiener Linien's S-/U-Bahn marker (operator decision 2026-11-04).

"N71: Rennweg S" stood in the feed from 22.10. to 06.11.2026; the operator
wants "Rennweg", in titles and texts, for every stop with such a marker.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import cast

import pytest

from src.feed_build.item_format import _format_item_content
from src.feed_types import FeedItem
from src.utils import wl_stop_markers
from src.utils.wl_stop_markers import without_stop_markers


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        ("N71: Rennweg S", "N71: Rennweg"),
        ("Fahrtbehinderung in Richtung Floridsdorf S U. Grund: Rettungseinsatz.",
         "Fahrtbehinderung in Richtung Floridsdorf. Grund: Rettungseinsatz."),
        ("zwischen Kagran U und Praterstern S U.", "zwischen Kagran und Praterstern."),
        ("Richtung Bhf. Atzgersdorf S: Hermesstraße", "Richtung Bhf. Atzgersdorf: Hermesstraße"),
        ("Parlament, U Volkstheater – Schwedenplatz U;", "Parlament, Volkstheater – Schwedenplatz;"),
        ("Stadion U, Handelskai", "Stadion, Handelskai"),
        ("ENKPLATZ U, GRILLGASSE", "ENKPLATZ, GRILLGASSE"),
        # The directory names the stop without a marker, WL's text has one.
        ("die Station Tscherttegasse U in Fahrtrichtung Siebenhirten U",
         "die Station Tscherttegasse in Fahrtrichtung Siebenhirten"),
        ("über Michelbeuern-AKH U …", "über Michelbeuern-AKH …"),
        ("Michelbeuern U AKH", "Michelbeuern AKH"),
        # A text cut inside the name keeps the place.
        ("in Richtung Floridsdorf S…", "in Richtung Floridsdorf…"),
        # Independent check 2026-11-04: a marker in brackets goes whole (ÖBB
        # writes every interchange so, WL once), a name before a period loses
        # a front marker too, and a list dash glued to a name keeps no marker.
        ("zwischen Wien Leopoldau Bahnhst (U) und Wien Hbf (U) nicht fahren.",
         "zwischen Wien Leopoldau Bahnhst und Wien Hbf nicht fahren."),
        ("Zugfahrten in Wien Hbf (U). Grund: Bauarbeiten.", "Zugfahrten in Wien Hbf. Grund: Bauarbeiten."),
        ("Haltestelle: Simmering (S U)", "Haltestelle: Simmering"),
        ("in Richtung Oper, Karlsplatz (U)", "in Richtung Oper, Karlsplatz"),
        ("Fahrtbehinderung in Richtung Parlament, U Volkstheater. Grund: Unfall.",
         "Fahrtbehinderung in Richtung Parlament, Volkstheater. Grund: Unfall."),
        ("Ersatzhaltestellen: -Johnstraße U -Simmering S U", "Ersatzhaltestellen: -Johnstraße -Simmering"),
        # A name WL writes with dots the directory leaves out ("Kaisermühlen,
        # VIC"); a name that ends in its own period ends the sentence with it.
        ("in Richtung Kaisermühlen, V.I.C. U Haltestelle: Kleehäufl",
         "in Richtung Kaisermühlen, V.I.C. Haltestelle: Kleehäufl"),
        ("in Richtung Kaisermühlen, V.I.C. U. …", "in Richtung Kaisermühlen, V.I.C. …"),
        ("in Richtung Kaisermühlen, V.I.C U: Umleitung", "in Richtung Kaisermühlen, V.I.C: Umleitung"),
        ("Betrieb nur bis Kledering, Bhf. S.", "Betrieb nur bis Kledering, Bhf."),
        # The two letters glued, as the directory writes seven stops ("Ottakring SU").
        ("Die Linie 46B fährt derzeit nur zwischen Ottakring SU und Predigtstuhl.",
         "Die Linie 46B fährt derzeit nur zwischen Ottakring und Predigtstuhl."),
        ("62A in Richtung Bahnhof Meidling SU, N61 in Richtung Maurer Hauptplatz",
         "62A in Richtung Bahnhof Meidling, N61 in Richtung Maurer Hauptplatz"),
    ],
)
def test_a_stop_shows_without_its_marker(text: str, shown: str) -> None:
    assert without_stop_markers(text) == shown


@pytest.mark.parametrize(
    "text",
    [
        "Unregelmäßige Intervalle in beiden Richtungen U. Linie 36A",  # cut before "U6"
        "U: WE LOVE SONG CONTEST AND U",
        "Ein Schienenersatzverkehr mit Autobussen wird für S …",
        "der S-Bahn und der U-Bahn",
        "Die Linie U6 fährt",
        "Kagran U 26A",  # a stop area of bus 26A, not a marker
        "Linien S 45 und S 50",
        "Matzleinsdorfer Plaz S",  # WL's typo stays (decision 2026-10-29, #2023)
        "Plan (A) und Test (S1)",  # a bracket with more than marker letters
        "S S",
        "Der SU-Bahnhof und der SUV",
    ],
)
def test_no_stop_no_change(text: str) -> None:
    assert without_stop_markers(text) == text


def test_every_marked_stop_of_the_directory_loses_its_marker() -> None:
    # Guard for every directory refresh: each stop WL names with a marker
    # shows without it (a marker before a number, "Kagran U 26A", is none).
    marker = re.compile(r"(?:^|\s)(?:SU?|U)(?=$|[\s,(])(?!\s*\d)")
    path, column = wl_stop_markers._WL_STOP_LISTS[0]
    with path.open(encoding="utf-8-sig") as handle:
        names = {" ".join(row[column].split()) for row in csv.DictReader(handle, delimiter=";")}
    marked = sorted(n for n in names if marker.search(n))
    assert len(marked) > 100
    for name in marked:
        assert not marker.search(without_stop_markers(name)), name


def test_a_stop_the_directory_knows_only_with_the_letters_glued(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stops = tmp_path / "stops.csv"
    stops.write_text("StopText\nNeudorf SU\n", encoding="utf-8")
    monkeypatch.setattr(wl_stop_markers, "_WL_STOP_LISTS", ((stops, "StopText"),))
    wl_stop_markers._marker_words.cache_clear()
    try:
        assert without_stop_markers("Betrieb nur bis Neudorf SU.") == "Betrieb nur bis Neudorf."
    finally:
        monkeypatch.undo()
        wl_stop_markers._marker_words.cache_clear()


def test_the_feed_item_reads_rennweg() -> None:
    item = {
        "source": "Wiener Linien",
        "category": "Hinweis",
        "title": "N71: Rennweg S",
        "description": (
            "Rennweg 20-24 → Rennweg 20-24, Hauptfahrbahn. Haltestellenverlegung der Linie N71 "
            "in Richtung Kaiserebersdorf, Zinnergasse. Haltestelle: Rennweg S. Grund: Gleisbau."
        ),
        "guid": "rennweg-n71",
    }
    formatted = _format_item_content(cast(FeedItem, item), "rennweg-n71", None, None)
    assert formatted.title_out == "N71: Rennweg"
    assert " S." not in formatted.desc_text_truncated
    assert "Rennweg S" not in formatted.desc_cdata


def test_a_name_with_dots_loses_its_marker_where_the_text_is_cut() -> None:
    # 92B, 18.08.2026: the cut at 180 characters ends on WL's "Kaisermühlen,
    # V.I.C. U." Since 2026-11-12 it keeps a "U." that ends its sentence
    # (``src/feed_build/abbreviations.py``), so the marker goes here.
    item = {
        "source": "Wiener Linien",
        "category": "Hinweis",
        "title": "92B: Kleehäufel in beiden Richtungen",
        "description": (
            "<p>Haltestellenverlegung der Linie 92B in Richtung Kaiserm&uuml;hlen, V.I.C. U</p>"
            "<p>Haltestelle: Kleeh&auml;ufl</p>"
            "<p>Von: Am Kaiserm&uuml;hlendamm vor Zufahrt zum Campingplatz</p>"
            "<p>Nach: etwa 50 Meter gegen die Fahrtrichtung</p>"
            "<p>Dauer: Ab 24. August 2026, etwa 07:00 Uhr bis 25. August 2026, etwa 17:00 Uhr</p>"
            "<p>Grund: Instandsetzungsarbeiten</p>"
        ),
        "guid": "kleehaeufl-92b",
    }
    formatted = _format_item_content(cast(FeedItem, item), "kleehaeufl-92b", None, None)
    assert formatted.desc_text_truncated.endswith("in Richtung Kaisermühlen, V.I.C. …")


def test_a_marker_behind_an_html_entity_goes_too() -> None:
    # 72A, October 2026: WL wrote "Haidestra&szlig;e S" in the HTML; the
    # "Haltestelle:" line only repeats the title once both read "Haidestraße".
    item = {
        "source": "Wiener Linien",
        "category": "Hinweis",
        "title": "72A: Haidestraße S",
        "description": (
            "<p>Haltestellenverlegung der Linie 72A in Richtung Hasenleiten</p>"
            "<p>Haltestelle: Haidestra&szlig;e S</p>"
            "<p>Von: Lautenschl&auml;gergasse nach Haidestra&szlig;e</p>"
            "<p>Nach: 1. Haidequerstra&szlig;e gegen&uuml;ber 3A</p>"
            "<p>Grund: Arbeiten an einer Gasleitung</p>"
        ),
        "guid": "haidestrasse-72a",
    }
    formatted = _format_item_content(cast(FeedItem, item), "haidestrasse-72a", None, None)
    assert formatted.title_out == "72A: Haidestraße"
    assert "Haltestelle:" not in formatted.desc_text_truncated
    assert "Grund: Arbeiten an einer Gasleitung." in formatted.desc_text_truncated


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Published 20.05.2026 and 22.-24.09.2026; operator decision 2026-11-08.
        ("Wien Liechtenwerder Platz (WL) ↔ Mödling ↔ Wien Liesing", "Wien Liechtenwerder Platz ↔ Mödling ↔ Wien Liesing"),
        ("REX 6: Wien Baumgarten (WL) ↔ Ebenfurth", "REX 6: Wien Baumgarten ↔ Ebenfurth"),
        ("Wien Bhf. Meidling (WL)", "Wien Bhf. Meidling"),
        # Only the directory's bracket behind a name.
        ("(WL)-Netz", "(WL)-Netz"),
        ("Wien Baumgarten (WLAN)", "Wien Baumgarten (WLAN)"),
    ],
)
def test_directory_wl_marker_goes(text: str, expected: str) -> None:
    assert without_stop_markers(text) == expected

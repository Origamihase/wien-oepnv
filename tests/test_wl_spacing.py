"""WL texts without spaces between their parts (since 23.11.2026, KI-Wächter #2226-#2241)."""

from __future__ import annotations

import pytest

from src.feed_build.cache_filters import _post_filter_wl
from src.feed_build.wl_spacing import repair_wl_spacing


@pytest.mark.parametrize(
    ("raw", "repaired"),
    [
        # I20261201-0045, 01.12.2026: glued parts and an English label.
        (
            "Linie 44:Unregelmäßige Intervalle in Richtung Schottentor U.Line 44:Grund: Falschparker.",
            "Linie 44: Unregelmäßige Intervalle in Richtung Schottentor U. Grund: Falschparker.",
        ),
        # I20261202-0030, 02.12.2026: no mark at all before "Voraussichtliche Dauer".
        (
            "Linie 43:Fahrtbehinderung in Richtung Wattgasse, Betriebsbahnhof HernalsVoraussichtliche "
            "Dauer: 10:25 Uhr.Grund: Verkehrsunfall im Bereich Jörgerstraße.",
            "Linie 43: Fahrtbehinderung in Richtung Wattgasse, Betriebsbahnhof Hernals. Voraussichtliche "
            "Dauer: 10:25 Uhr. Grund: Verkehrsunfall im Bereich Jörgerstraße.",
        ),
        # An English copy of a segment leaves the German text.
        (
            "Linie U4: Unregelmäßige Intervalle in beiden Richtungen. Line U4: Delays in both "
            "directions. Grund: Schadhaftes Fahrzeug.",
            "Linie U4: Unregelmäßige Intervalle in beiden Richtungen. Grund: Schadhaftes Fahrzeug.",
        ),
        # The English segment without its full stop ends where the next German one begins.
        (
            "Linie 11:Fahrtbehinderung in Richtung Zinnergasse.Line 11:Disruption towards "
            "ZinnergasseLinie 71:Fahrtbehinderung in Richtung Zinnergasse.Grund: Polizeieinsatz.",
            "Linie 11: Fahrtbehinderung in Richtung Zinnergasse. Linie 71: Fahrtbehinderung in "
            "Richtung Zinnergasse. Grund: Polizeieinsatz.",
        ),
        # After a line number the next part is found by its first word.
        (
            "Linie 1: Betrieb nur zwischen Reumannplatz und Schwedenplatz U.Ersatz: Linien U1 und "
            "80A.Voraussichtliche Dauer: Nicht absehbar.",
            "Linie 1: Betrieb nur zwischen Reumannplatz und Schwedenplatz U. Ersatz: Linien U1 und "
            "80A. Voraussichtliche Dauer: Nicht absehbar.",
        ),
        ("Linie 12:Unregelmäßige Intervalle.. Grund: X.", "Linie 12: Unregelmäßige Intervalle. Grund: X."),
        (
            "Linie 44: Unregelmäßige Intervalle in beiden Richtungen Grund: Rettungseinsatz.",
            "Linie 44: Unregelmäßige Intervalle in beiden Richtungen. Grund: Rettungseinsatz.",
        ),
        (
            "Linie 9:Fahrtbehinderung.Voraussichtliche Dauer: 13:50 uhr. im Haltestellenbereich Elterleinplatz.",
            "Linie 9: Fahrtbehinderung. Voraussichtliche Dauer: 13:50 Uhr. im Haltestellenbereich Elterleinplatz.",
        ),
    ],
)
def test_wl_parts_get_their_spaces_back(raw: str, repaired: str) -> None:
    assert repair_wl_spacing(raw) == repaired


@pytest.mark.parametrize(
    "text",
    [
        "Linie 5: Fahrtbehinderung in Richtung Westbahnhof S U. Grund: Rettungseinsatz.",
        "Betrieb bis Bhf. Meidling.",
        "Am 23.11.2026 bis 10.12. fährt die Linie 5A um 10:25 Uhr.",
        "Weiter … Grund...",
        "Umleitung in Richtung Stefan-Fadinger-Platz.",
    ],
)
def test_texts_with_their_spaces_stay(text: str) -> None:
    assert repair_wl_spacing(text) == text


def test_html_notice_gets_only_the_safe_repairs() -> None:
    # N20261117-0001 (1A Polizeiübung, 23.11.2026); a link keeps its dots.
    raw = '<p>zwischen ca. 10:00 Uhr bis ca.11:00 Uhr</p><a href="https://x.at/a.Png">Plan</a>'
    assert repair_wl_spacing(raw) == (
        '<p>zwischen ca. 10:00 Uhr bis ca. 11:00 Uhr</p><a href="https://x.at/a.Png">Plan</a>'
    )


def test_the_cache_filter_repairs_before_it_strips_the_prefix() -> None:
    item = {
        "source": "Wiener Linien",
        "category": "Störung",
        "title": "44: Falschparker",
        "description": "Linie 44:Unregelmäßige Intervalle in Richtung Schottentor U.Line 44:Grund: Falschparker.",
    }
    (out,) = _post_filter_wl([item])
    assert out["description"] == "Unregelmäßige Intervalle in Richtung Schottentor U. Grund: Falschparker."

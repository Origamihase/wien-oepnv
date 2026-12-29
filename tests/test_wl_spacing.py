"""WL texts without spaces between their parts (since 23.11.2026, KI-Wächter #2226-#2241)."""

from __future__ import annotations

import pytest

from src.feed_build.cache_filters import _post_filter_wl
from src.feed_build.wl_spacing import close_wl_sentences, repair_wl_spacing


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


@pytest.mark.parametrize(
    ("raw", "closed"),
    [
        # 60A, I20261229-0008, 29.12.2026 (KI-Wächter issue #2285).
        (
            "umgeleitet. Voraussichtliche Dauer: 13:45 Uhr Grund dafür ist ein Polizeieinsatz.",
            "umgeleitet. Voraussichtliche Dauer: 13:45 Uhr. Grund dafür ist ein Polizeieinsatz.",
        ),
        # U6, 22.09.2026.
        (
            "kann wegen Bauarbeiten nicht eingehalten werden Die Störung dauert voraussichtlich bis 23:30 Uhr.",
            "kann wegen Bauarbeiten nicht eingehalten werden. Die Störung dauert voraussichtlich bis 23:30 Uhr.",
        ),
        # 2/74A, 10.10.2026.
        (
            "fährt nur zwischen St. Marx und Landstraße Weichen Sie ersatzweise auf die U-Bahn-Linien aus.",
            "fährt nur zwischen St. Marx und Landstraße. Weichen Sie ersatzweise auf die U-Bahn-Linien aus.",
        ),
        # 11, 24.09.2026: behind WL's marker.
        (
            "Fahrtbehinderung in Richtung Quartier Belvedere S Voraussichtliche Dauer: 08:30 Uhr.",
            "Fahrtbehinderung in Richtung Quartier Belvedere S. Voraussichtliche Dauer: 08:30 Uhr.",
        ),
        ("Kein Betrieb (Unfall) Grund: Rettungseinsatz.", "Kein Betrieb (Unfall). Grund: Rettungseinsatz."),
        ("Betrieb ab Augasse Ersatz: Linien D und 2.", "Betrieb ab Augasse. Ersatz: Linien D und 2."),
        ("Umleitung ab Augasse Dauer: 10:15 Uhr.", "Umleitung ab Augasse. Dauer: 10:15 Uhr."),
        ("Umleitung ab Augasse Grund dafür ist ein Unfall.", "Umleitung ab Augasse. Grund dafür ist ein Unfall."),
        ("Kein Halt am Ring Der Bus fährt weiter.", "Kein Halt am Ring. Der Bus fährt weiter."),
        ("Kein Halt am Ring Das gilt bis Montag.", "Kein Halt am Ring. Das gilt bis Montag."),
        # The clock time of a duration ends its part, whatever follows.
        (
            "Voraussichtliche Dauer: ca. 10:15 Uhr Betrieb nur bis Augasse.",
            "Voraussichtliche Dauer: ca. 10:15 Uhr. Betrieb nur bis Augasse.",
        ),
    ],
)
def test_a_missing_full_stop_comes_back(raw: str, closed: str) -> None:
    assert close_wl_sentences(raw) == closed


@pytest.mark.parametrize(
    "text",
    [
        "Fahrtbehinderung. Voraussichtliche Dauer: 13:45 Uhr. Grund: Polizeieinsatz.",
        "Dauer: 01. Dezember 2026, 16:30 Uhr, voraussichtlich bis Betriebsschluss.",
        # A noun behind the clock time of running text is no new part.
        "Ab 10:15 Uhr Betrieb nur bis Augasse.",
        "Weiterfahrt als Ersatz: siehe Linie 5.",
        "Dauer: 10:15 Uhr bis 12:00 Uhr.",
        # In small letters both are the middle of a sentence.
        "Bitte weichen Sie auf die Linie 5 aus.",
        "Kein Betrieb, voraussichtliche Dauer: 10:15 Uhr.",
        "Betrieb ab Hütteldorf, die Züge und der Bus halten, das Sie betrifft.",
        # Two lines stay two lines.
        "Schadhafter Zug\nDie Linie 49 fährt nur bis Ring.",
        # A notice in HTML has its parts in elements.
        "<p>Umleitung ab Augasse Grund: Bauarbeiten</p>",
        "",
    ],
)
def test_a_text_without_that_slip_stays(text: str) -> None:
    assert close_wl_sentences(text) == text


def test_the_cache_filter_closes_the_text_and_not_the_title() -> None:
    # The display title is the two lines of its text in one and stays comparable with them.
    item = {
        "source": "Wiener Linien",
        "category": "Störung",
        "title": "49: Schadhafter Zug Benützen Sie die Linie 52",
        "description": "Kein Betrieb ab Breitensee Benützen Sie die Linie 52.",
    }
    (out,) = _post_filter_wl([item])
    assert out["title"] == "49: Schadhafter Zug Benützen Sie die Linie 52"
    assert out["description"] == "Kein Betrieb ab Breitensee. Benützen Sie die Linie 52."

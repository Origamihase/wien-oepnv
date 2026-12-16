"""A WL board arrow in front of a closing mark takes its space along (KI-Wächter, issue #2264).

"D: Demonstration" read "Umleitung! Züge halten gegenüber (Richtung
Schottenring )" on 15.12.2026: WL's board text ends on "(Richtung
Schottenring >)", and dropping the arrow left the space before the bracket.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

import pytest

from src import build_feed
from src.feed_types import FeedItem
from src.providers.wl_title_tidy import _tidy_title_wl, drop_angle_marks, drop_arrow_before_mark


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # R45-136, 15.12.2026.
        (
            "Demonstration Umleitung! Züge halten gegenüber (Richtung Schottenring >)",
            "Demonstration Umleitung! Züge halten gegenüber (Richtung Schottenring)",
        ),
        ("Betrieb ab Resselgasse (Karlsplatz >)", "Betrieb ab Resselgasse (Karlsplatz)"),
        ("Halten gegenüber (Umleitung via Schwedenplatz >)", "Halten gegenüber (Umleitung via Schwedenplatz)"),
        (
            "Verkehrsunfall im Haltestellenbereich Thaliastraße >, Koppstraße.",
            "Verkehrsunfall im Haltestellenbereich Thaliastraße, Koppstraße.",
        ),
        ("Polizeieinsatz im Haltestellenbereich Oper, Karlsplatz >.", "Polizeieinsatz im Haltestellenbereich Oper, Karlsplatz."),
        # Both directions ("< >") go as one.
        ("Züge halten bei Linie 5 (Richtung Westbahnhof < >)", "Züge halten bei Linie 5 (Richtung Westbahnhof)"),
        # Unchanged as before: a trailing arrow, one before a name, one glued to a word.
        ("Betrieb ab Schwedenplatz >", "Betrieb ab Schwedenplatz"),
        ("Betrieb ab Schwedenplatz > Praterstern", "Betrieb ab Schwedenplatz Praterstern"),
        ("Bhf. Hütteldorf ÖBB-Ersatzbus für <80", "Bhf. Hütteldorf ÖBB-Ersatzbus für 80"),
        ("Betrieb ab Währinger Str.>", "Betrieb ab Währinger Str."),
    ],
)
def test_title_drops_the_arrow_and_its_space(raw: str, expected: str) -> None:
    assert _tidy_title_wl(raw) == expected
    assert " ".join(drop_angle_marks(raw).split()) == expected


def test_only_an_arrow_before_a_mark_goes_in_the_text() -> None:
    # The text keeps an arrow before a name (it says where to) and a glyph glued to a word.
    assert drop_arrow_before_mark("Betrieb ab Schwedenplatz > Praterstern") == "Betrieb ab Schwedenplatz > Praterstern"
    assert drop_arrow_before_mark("Text mit <b>x</b>.") == "Text mit <b>x</b>."
    assert drop_arrow_before_mark("(Richtung Schottenring >)") == "(Richtung Schottenring)"


@pytest.mark.timeout(5)
def test_a_long_run_of_spaces_and_arrows_is_read_once() -> None:
    text = "a" + " " * 50_000 + "b"
    assert drop_arrow_before_mark(text) == text
    arrows = "a" + " >" * 50_000 + "x"
    assert drop_arrow_before_mark(arrows) == arrows


def test_the_feed_text_has_no_space_before_the_bracket() -> None:
    item = cast(
        FeedItem,
        {
            "title": "D: Demonstration",
            "description": "Umleitung! Züge halten gegenüber (Richtung Schottenring >)",
            "source": "Wiener Linien",
            "category": "Störung",
            "guid": "test",
            "link": "",
        },
    )
    now = datetime(2026, 12, 15, 17, 40, tzinfo=UTC)
    formatted = build_feed._format_item_content(item, ident="t", starts_at=now, ends_at=None, split_reason=True)
    assert "(Richtung Schottenring)" in formatted.desc_text_truncated
    assert "Schottenring )" not in formatted.desc_text_truncated

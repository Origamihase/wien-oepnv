"""A WL display ticker on two board lines: cause in the title, the rest in the text.

Operator decision 03.12.2026 ("erste Zeile Titel, Rest Text"), KI-Wächter
issues #2228 and #2229. Texts from the WL cache of 26.11.2026.
"""

from __future__ import annotations

from src.feed_build.title_words import _board_split, _finish_reason_title, _reason_and_fragment


def test_the_first_board_line_is_the_cause() -> None:
    title = "31: Witterung Einstieg bei Linie 1"
    assert _reason_and_fragment(title) is None
    assert _reason_and_fragment(title, "Witterung\nEinstieg bei Linie 1") == ("31: Witterung", "Einstieg bei Linie 1")


def test_a_longer_first_line_with_line_numbers() -> None:
    title = "5/12/43/44: Witterung Züge der Linien 5 und 12 Halten bei den Linien 43 und 44"
    board = "Witterung Züge der Linien 5 und 12\nHalten bei den Linien 43 und 44"
    assert _board_split(title, board) == (
        "5/12/43/44: Witterung Züge der Linien 5 und 12",
        "Halten bei den Linien 43 und 44",
    )


def test_the_known_joints_still_come_first() -> None:
    # "Betrieb ab" is a consequence the word list knows; the board agrees.
    title = "11: Witterung Betrieb ab Enkplatz, Grillgasse"
    assert _reason_and_fragment(title, "Witterung\nBetrieb ab Enkplatz, Grillgasse") == (
        "11: Witterung",
        "Betrieb ab Enkplatz, Grillgasse",
    )


def test_board_lines_that_are_no_cause_stay_one_line() -> None:
    cases = {
        "31: Züge halten bei Linie 31": "Züge halten bei\nLinie 31",
        "25/26: Linien 25 und 26 Betrieb ab Josef-Baumann-Gasse": "Linien 25 und 26\nBetrieb ab Josef-Baumann-Gasse",
        "26E: Busse halten Satzingerweg 41": "Busse halten\nSatzingerweg 41",
        "27: Linie 25 in Tokiostraße benützen": "Linie 25 in\nTokiostraße benützen",
        "26E: Ersatzbus hält Karl-Waldbrunner-Platz": "Ersatzbus\nhält Karl-Waldbrunner-Platz",
        "9: Witterung Einstieg bei Linie 1": "Witterung",
        "N29: Derzeit längere Wartezeiten!": "Derzeit längere\nWartezeiten!",
    }
    for title, board in cases.items():
        assert _board_split(title, board) is None, title


def test_the_board_must_be_the_title() -> None:
    # A description that says more than the title is WL's text, not the board.
    assert _board_split("31: Witterung", "Witterung\nEinstieg bei Linie 1") is None


def test_the_closing_mark_the_title_lost_still_splits() -> None:
    # 38A on 08.12.2026 (KI-Wächter issue #2258): the title had lost the "!"
    # the board keeps, the split failed and the text read only "[Seit 20:37]".
    title = "38A: Wetterlage Derzeit kein Betrieb"
    board = "Wetterlage\nDerzeit kein Betrieb!"
    assert _reason_and_fragment(title, board) == ("38A: Wetterlage", "Derzeit kein Betrieb!")
    short_title, summary = _finish_reason_title(title, "", "", split=True, board=board)
    assert (short_title, summary) == ("38A: Wetterlage", "Derzeit kein Betrieb!")
    # Another text is still no board, closing mark or not.
    assert _board_split(title, "Wetterlage\nDerzeit kein Betrieb, bitte warten!") is None

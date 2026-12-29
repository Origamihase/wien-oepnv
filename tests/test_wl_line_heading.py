"""WL's heading over a display text: "**Störung U2**", "U2 Störung" and "Linie U4" all read "Störung".

Found by the KI-Wächter in the feed of 28.12.2026: "U2: **Störung U2** Kein
Betrieb …" over nothing but the time line. The texts with a date are WL's own,
from the WL cache of May to December 2026, some without their last sentences.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, cast
from unittest.mock import MagicMock

import pytest

import src.build_feed as bf
from src.feed.merge import deduplicate_fuzzy
from src.feed_build.cache_filters import _post_filter_wl
from src.feed_build.item_format import _format_item_content
from src.feed_build.title_words import _finish_reason_title, _reason_and_fragment
from src.feed_build.wl_causes import _cause_key
from src.feed_build.wl_line_heading import plain_line_heading
from src.feed_build.wl_ticker_text import _closure_said
from src.feed_types import FeedItem
from src.ki_entscheidung.candidates import unclear_class
from tests._conftest.build_feed_bindings import setattr_all

# 28.12.2026, 14:16 Vienna time: U2 closed between Rathaus and Schottenring.
_START = datetime(2026, 12, 28, 13, 16, tzinfo=UTC)


def _wl(title: str, description: str, minute: int = 0, **more: Any) -> dict[str, Any]:
    start = _START + timedelta(minutes=minute)
    return {
        "source": "Wiener Linien", "category": "Störung", "title": title, "description": description,
        "guid": f"{title}|{minute}", "_identity": f"wl|{title}|{minute}", "pubDate": start, "starts_at": start,
        "ends_at": start + timedelta(hours=3), **more,
    }


def _read(title: str, description: str) -> tuple[str, str]:
    """Title and text of one message as the feed build reads it from the cache."""
    (item,) = _post_filter_wl([_wl(title, description)])
    return item["title"], item["description"]


def _joined(*items: dict[str, Any]) -> list[FeedItem]:
    """WL's messages after those of one line are joined."""
    read = cast(list[FeedItem], bf._normalize_item_datetimes(_post_filter_wl(list(items))))
    fuzzy = deduplicate_fuzzy(cast(list[dict[str, Any]], bf._dedupe_items(read)))
    return bf._merge_wl_ticker_clusters(cast(list[FeedItem], fuzzy))


def _shown(*items: dict[str, Any]) -> list[tuple[str, str]]:
    """Titles and texts as the German feed shows them, without the time line."""
    formatted = [_format_item_content(item, "x", None, None) for item in _joined(*items)]
    return [(content.title_out, content.desc_text_truncated) for content in formatted]


# ---------------- One heading in many spellings ----------------

_SPELLINGS = [
    # 28.12.2026: the marks hid the heading from every rule that knows it.
    (
        "U2: **Störung U2** Kein Betrieb zwischen Rathaus und Schottenring",
        "**Störung U2**\nKein Betrieb zwischen Rathaus und Schottenring",
        "Kein Betrieb zwischen Rathaus und Schottenring",
    ),
    # 09.09.2026: no line break, the closing marks end the heading.
    (
        "U2: **Störung U2** Kein Betrieb zwischen Schottenring und Rathaus",
        "**Störung U2** Kein Betrieb zwischen Schottenring und Rathaus",
        "Kein Betrieb zwischen Schottenring und Rathaus",
    ),
    # 10.07.2026: the line first.
    (
        "U3: **U3 Störung** Kein Betrieb zwischen Landstraße und Schlachthausgasse",
        "**U3 Störung**\nKein Betrieb zwischen Landstraße und Schlachthausgasse",
        "Kein Betrieb zwischen Landstraße und Schlachthausgasse",
    ),
    # 11.12.2026: without marks; the fetch had taken the line from the title.
    (
        "U2: Störung Kein Betrieb zwischen Rathaus und Schottenring",
        "U2 Störung\nKein Betrieb zwischen Rathaus und Schottenring",
        "Kein Betrieb zwischen Rathaus und Schottenring",
    ),
    # 11.12.2026: the fetch had taken the whole heading from the title.
    (
        "U4: Kein Betrieb zw Hietzing und Hütteldorf",
        "Störung U4\nKein Betrieb zw Hietzing und Hütteldorf",
        "Kein Betrieb zw Hietzing und Hütteldorf",
    ),
    # 22.07.2026: "Linie" in front of the line.
    (
        "U2: Linie U2 Kein Betrieb zwischen Schottenring und Schottentor",
        "Störung Linie U2\nKein Betrieb zwischen Schottenring und Schottentor",
        "Kein Betrieb zwischen Schottenring und Schottentor",
    ),
    # 08.09.2026: only the line.
    (
        "U4: Linie U4 Kein Betrieb zwischen Hütteldorf und Ober St. Veit",
        "Linie U4\nKein Betrieb zwischen Hütteldorf und Ober St. Veit",
        "Kein Betrieb zwischen Hütteldorf und Ober St. Veit",
    ),
    # 27.11.2026: the title gets its missing space back like the text.
    (
        "U4: Linie U4 Kein Betrieb zw.Heiligenstadt und Schottenring",
        "Linie U4\nKein Betrieb zw.Heiligenstadt und Schottenring",
        "Kein Betrieb zw. Heiligenstadt und Schottenring",
    ),
    # 26.07.2026: another text than "Kein Betrieb".
    (
        "U2: U2 Station Volkstheater kann nicht eingehalten werden!",
        "Störung U2\nStation Volkstheater kann nicht eingehalten werden!",
        "Station Volkstheater kann nicht eingehalten werden!",
    ),
    # Not seen yet: the word alone, which the fetch takes from a title's start.
    ("U2: Kein Betrieb ab Karlsplatz", "Störung\nKein Betrieb ab Karlsplatz", "Kein Betrieb ab Karlsplatz"),
    # Two lines, named both, with and without the word; a tram with it.
    ("U1/U2: Störung U1, U2 Kein Betrieb", "Störung Linien U1 und U2\nKein Betrieb", "Kein Betrieb"),
    ("U1/U4: Linien U1 und U4 Kein Betrieb", "Linien U1 und U4\nKein Betrieb", "Kein Betrieb"),
    ("O: Störung Linie O Kein Betrieb", "Störung Linie O\nKein Betrieb", "Kein Betrieb"),
]


@pytest.mark.parametrize(("title", "text", "below"), _SPELLINGS)
def test_a_heading_that_only_names_the_line_reads_stoerung(title: str, text: str, below: str) -> None:
    prefix = title.split(":")[0]
    assert _read(title, text) == (f"{prefix}: Störung {below}", f"Störung\n{below}")


@pytest.mark.parametrize(("title", "text", "below"), _SPELLINGS)
def test_the_feed_shows_the_heading_over_the_text(title: str, text: str, below: str) -> None:
    # Operator decision 2026-12-03, "erste Zeile Titel, Rest Text". Until
    # 29.12.2026 the title held everything over nothing but the time line (U2,
    # 28.12.2026, 17:33) or over the same sentence once more (U4, 27.11.2026).
    sentence = below if below.endswith("!") else f"{below}."
    assert _shown(_wl(title, text)) == [(f"{title.split(':')[0]}: Störung", sentence)]


@pytest.mark.parametrize(("title", "text", "below"), _SPELLINGS)
def test_what_the_rule_wrote_it_leaves_alone(title: str, text: str, below: str) -> None:
    item = plain_line_heading(_wl(title, text))
    assert plain_line_heading(item) is item


def test_the_english_title_reads_disruption(monkeypatch: pytest.MonkeyPatch) -> None:
    # The model alone read "U2: Disorder".
    model = MagicMock(side_effect=AssertionError("model must not run"))
    setattr_all(monkeypatch, bf, "_get_translation_pipeline", lambda: model)
    english = bf._translate_text_attempt("U2: Störung", ident="x", source="Wiener Linien", category="Störung")
    assert english == "U2: disruption"


# ---------------- Any other heading and first line stays ----------------


@pytest.mark.parametrize("text", ["**Verspätung**\nSchadhaftes Fahrzeug", "**Verspätung** Schadhaftes Fahrzeug"])
def test_a_heading_with_a_cause_stays_without_its_marks(text: str) -> None:
    # 9 on 18.09.2026. The marks end the cause where WL wrote no line break.
    title, read = _read("9: **Verspätung** Schadhaftes Fahrzeug", text)
    assert (title, read) == ("9: Verspätung Schadhaftes Fahrzeug", "Verspätung\nSchadhaftes Fahrzeug")
    assert _reason_and_fragment(title, read) == ("9: Verspätung", "Schadhaftes Fahrzeug")


@pytest.mark.parametrize(
    ("title", "text"),
    [
        # It names one of two lines, so it says which.
        ("U2/U4: Störung U2 Kein Betrieb", "Störung U2\nKein Betrieb"),
        # Another line than the item's.
        ("U4: Linie U6 Kein Betrieb", "Linie U6\nKein Betrieb"),
        # Track works from 14.09.2026, with both lines in front too: such a heading says "Störung" only at the U-Bahn.
        ("25: Linien 25 und 26 Betrieb ab Josef-Baumann-Gasse", "Linien 25 und 26\nBetrieb ab Josef-Baumann-Gasse"),
        ("25/26: Linien 25 und 26 Betrieb ab Josef-Baumann-Gasse", "Linien 25 und 26\nBetrieb ab Josef-Baumann-Gasse"),
        ("26: Linie 26 Züge halten in Tokiostraße", "Linie 26\nZüge halten in Tokiostraße"),
        ("U2/2: Linien U2 und 2 Kein Betrieb", "Linien U2 und 2\nKein Betrieb"),
        ("U6E: Linie U6E Busse halten Josefstädter Straße", "Linie U6E\nBusse halten Josefstädter Straße"),
        # No word at all.
        ("U2: !!! Kein Betrieb", "!!!\nKein Betrieb"),
        # The sentence goes on in the next board line.
        ("U2: Linie U2 ab Karlsplatz", "Linie U2\nab Karlsplatz"),
        # The first line says more than the line's name (10, June and September 2026).
        ("10: Störung an einem Bahnübergang Betrieb ab Hietzing", "Störung an einem Bahnübergang\nBetrieb ab Hietzing"),
        ("25: Betriebsstörung Betrieb ab Kagran", "Betriebsstörung\nBetrieb ab Kagran"),
        # Nothing stands below it.
        ("U2: Störung", "Störung U2"),
        # A sentence of WL's long message, and a text in HTML.
        ("U2: Stellwerksstörung", "Die Linie U2 fährt derzeit nicht zwischen Rathaus und Schottenring."),
        ("U2: Arbeiten am Stellwerk", "<h2>Störung U2</h2>\n<p>Wegen Arbeiten am Stellwerk …</p>"),
        # WL's test of its displays: one asterisk is no markup.
        ("18: !=+-*#/., &;:_@'()?", "!=<>+-*#/., &;:_@'()?"),
    ],
)
def test_everything_else_stays_as_it_is(title: str, text: str) -> None:
    item = _wl(title, text)
    assert plain_line_heading(item) is item


def test_a_notice_keeps_its_heading() -> None:
    # "Störung U2" over a notice says that it is a disruption, which the notice does not.
    item = _wl("U2: Störung U2 Kein Betrieb ab 20 Uhr", "Störung U2\nKein Betrieb ab 20 Uhr", category="Hinweis")
    assert plain_line_heading(item) is item


def test_a_title_that_says_something_else_stays() -> None:
    item = plain_line_heading(
        _wl("U2: Störung Schottentor gesperrt", "Störung U2\nKein Betrieb zwischen Rathaus und Schottenring")
    )
    assert item["title"] == "U2: Störung Schottentor gesperrt"
    assert item["description"] == "Kein Betrieb zwischen Rathaus und Schottenring"


def test_a_title_may_hold_only_the_heading() -> None:
    assert _read("U2: Störung U2", "Störung U2 \n Kein Betrieb ab Karlsplatz") == ("U2: Störung", "Störung\nKein Betrieb ab Karlsplatz")


def test_marks_leave_every_other_place_too() -> None:
    item = plain_line_heading(_wl("U2: Kein Betrieb **ab Karlsplatz**", "Kein Betrieb **ab Karlsplatz** Richtung Seestadt"))
    assert (item["title"], item["description"]) == ("U2: Kein Betrieb ab Karlsplatz", "Kein Betrieb ab Karlsplatz Richtung Seestadt")
    item = plain_line_heading(_wl("**Verspätung** ab **Kagran**", "** Verspätung **ab **Kagran**Richtung Leopoldau"))
    assert (item["title"], item["description"]) == ("Verspätung ab Kagran", "Verspätung\nab Kagran Richtung Leopoldau")
    # One asterisk is no markup, at the start of a text neither.
    item = plain_line_heading(_wl("U2: Kein Betrieb", "*Achtung* **Störung U2**\nKein Betrieb"))
    assert item["description"] == "*Achtung* Störung U2\nKein Betrieb"
    # Nothing stands below the heading.
    assert plain_line_heading(_wl("U2: **Störung U2**", "**Störung U2**"))["description"] == "Störung U2"
    # WL forgot the closing marks, or the space behind them.
    assert plain_line_heading(_wl("U2: **Störung U2 Kein Betrieb", "**Störung U2\nKein Betrieb"))["description"] == "Störung\nKein Betrieb"
    assert plain_line_heading(_wl("U2: Kein Betrieb", "**Störung U2**Kein Betrieb"))["description"] == "Störung\nKein Betrieb"


def test_an_item_without_title_or_text_passes() -> None:
    for item in ({"title": "U2: **Störung U2**"}, {"description": "**Störung U2**\nKein Betrieb"}, {"title": None, "description": None}):
        assert plain_line_heading(item) is item


# ---------------- "Störung" says that something happened, not what ----------------

_LONG = (
    "Linie U2: Die Linie U2 fährt derzeit nicht zwischen Rathaus und Schottenring. Ersatz: Linien D, 1 und 71. "
    "Voraussichtliche Dauer: Nicht absehbar. Grund: Stellwerksstörung im Haltestellenbereich Volkstheater."
)
_DISPLAY = (
    "U2: **Störung U2** Kein Betrieb zwischen Rathaus und Schottenring",
    "**Störung U2**\nKein Betrieb zwischen Rathaus > und Schottenring >",
)


def test_the_closed_section_stands_once() -> None:
    # U2 on 28.12.2026, 15:31: "Störung U2 Kein Betrieb zwischen Rathaus und
    # Schottenring. Die Linie U2 fährt derzeit nicht zwischen Rathaus und
    # Schottenring." took both sentences the feed shows, "Ersatz: …" was gone.
    assert _shown(_wl("U2: Stellwerksstörung", _LONG), _wl(*_DISPLAY, 62)) == [(
        "U2: Stellwerksstörung",
        "Die Linie U2 fährt derzeit nicht zwischen Rathaus und Schottenring. Ersatz: Linien D, 1 und 71. "
        "Voraussichtliche Dauer: Nicht absehbar.",
    )]


@pytest.mark.parametrize(("long_message", "display"), [(0, 17), (0, 5), (5, 0)])
def test_the_heading_is_no_second_cause(long_message: int, display: int) -> None:
    # U2 on 11.12.2026: "U2: Störung, Schadhaftes Fahrzeug". WL turned the ends round.
    text = "Die Linie U2 fährt derzeit nicht zwischen Schottenring und Rathaus. Grund: Schadhaftes Fahrzeug."
    section = "Kein Betrieb zwischen Rathaus und Schottenring"
    (item,) = _joined(
        _wl("U2: Schadhaftes Fahrzeug", text, long_message), _wl(f"U2: Störung {section}", f"U2 Störung\n{section}", display),
    )
    assert (item["title"], item["description"]) == ("U2: Schadhaftes Fahrzeug", text)


_SECTION = "Kein Betrieb zwischen Westbahnhof und Längenfeldgasse"


@pytest.mark.parametrize(
    ("minute", "text"),
    [
        (-3, f"{_SECTION}; Betrieb ab Westbahnhof."),
        (3, f"Betrieb ab Westbahnhof; {_SECTION}."),
        # Beyond the publication window of 10 minutes.
        (40, f"Betrieb ab Westbahnhof; {_SECTION}."),
    ],
)
def test_the_heading_is_no_second_cause_among_display_texts(minute: int, text: str) -> None:
    # Not seen yet.
    assert _shown(
        _wl("U6: Rettungseinsatz Betrieb ab Westbahnhof", "Rettungseinsatz\nBetrieb ab Westbahnhof"),
        _wl(f"U6: Störung {_SECTION}", f"U6 Störung\n{_SECTION}", minute),
    ) == [("U6: Rettungseinsatz", text)]


def test_two_windows_with_one_cause_stay_one_incident() -> None:
    # Not seen yet. The first window opens with the heading, the cause follows.
    station = "Züge halten nicht in Gumpendorfer Straße"
    assert _shown(
        _wl(f"U6: Störung {_SECTION}", f"U6 Störung\n{_SECTION}"),
        _wl("U6: Rettungseinsatz Betrieb ab Westbahnhof", "Rettungseinsatz\nBetrieb ab Westbahnhof", 3),
        _wl(f"U6: Rettungseinsatz {station}", f"Rettungseinsatz\n{station}", 40),
    ) == [("U6: Rettungseinsatz", f"{_SECTION}; Betrieb ab Westbahnhof; {station}.")]


def test_the_display_text_stays_beside_the_stock_sentence() -> None:
    # U2 on 28.12.2026, 16:01: the long message says no measure any more.
    assert _shown(
        _wl("U2: Stellwerksstörung", "Nach einer Fahrtbehinderung kommt es zu unterschiedlichen Intervallen."), _wl(*_DISPLAY, 62),
    ) == [("U2: Stellwerksstörung", "Kein Betrieb zwischen Rathaus und Schottenring.")]


def test_two_display_texts_share_the_heading() -> None:
    # U1 on 08.09.2026, both from 10:45.
    section, station = "Kein Betrieb zwischen Vorgartenstraße und Kaisermühlen", "Station Donauinsel wird nicht eingehalten"
    assert _shown(
        _wl(f"U1: **U1 Störung** {section}", f"**U1 Störung**\n{section}"), _wl(f"U1: U1 {station}", f"Störung U1\n{station}", 1),
    ) == [("U1: Störung", f"{section}; {station}.")]


# U4 on 28.07.2026: works of the line since 03.07., then a closure at 05:29.
_CLOSED = (
    "U4: U4 Kein Betrieb zwischen Schönbrunn und Pilgramgasse",
    "Störung U4\nKein Betrieb zwischen Schönbrunn und Pilgramgasse",
)
_WORKS_TEXT = "Kein Betrieb zwischen Schwedenplatz und Landstraße-Wien Mitte. Grund: Bauarbeiten im Bereich Schwedenplatz."
_WORKS = [
    ("U4: Bauarbeiten", f"Linie U4: {_WORKS_TEXT}", ("U4: Bauarbeiten", _WORKS_TEXT)),
    # The same as a display text, as WL wrote it for line 31.
    (
        "U4: Kein Betrieb zwischen Schwedenplatz und Landstraße", "Bauarbeiten\nKein Betrieb zwischen Schwedenplatz und Landstraße",
        ("U4: Kein Betrieb zwischen Schwedenplatz und Landstraße", "Grund: Bauarbeiten."),
    ),
]


@pytest.mark.parametrize(("title", "text", "works"), _WORKS)
@pytest.mark.parametrize("minute", [-60, 3, 60, 36000])
def test_the_heading_joins_no_planned_works(title: str, text: str, works: tuple[str, str], minute: int) -> None:
    # An incident never joins planned works (operator decision 2026-11-03).
    assert sorted(_shown(_wl(title, text, ends_at=_START + timedelta(days=31)), _wl(*_CLOSED, minute))) == [
        works, ("U4: Störung", "Kein Betrieb zwischen Schönbrunn und Pilgramgasse."),
    ]


@pytest.mark.parametrize(("title", "text", "works"), _WORKS)
@pytest.mark.parametrize("minute", [-36000, 20])
def test_the_heading_joins_the_incident_beside_the_works(title: str, text: str, works: tuple[str, str], minute: int) -> None:
    incident = (
        "U4: Gegenstände im Gleis",
        "Die Linie U4 fährt derzeit nicht zwischen Schönbrunn und Pilgramgasse. Grund: Gegenstände im Gleis.",
    )
    assert sorted(_shown(
        _wl(title, text, minute, ends_at=_START + timedelta(days=31)), _wl(*incident), _wl(*_CLOSED, 24),
    )) == sorted([works, incident])


def test_the_heading_is_an_incident_for_the_time_line() -> None:
    # Without a cause Gemini is asked whether a message is sudden, and a begin
    # on the full hour reads "[Heute]". WL's "Störung" says that it is.
    (item,) = _joined(_wl("U2: Linie U2 Kein Betrieb ab Karlsplatz", "Störung Linie U2\nKein Betrieb ab Karlsplatz", -16))
    assert unclear_class(item, None, _START) is None
    assert bf._incident_since(item, cast(datetime, item.get("starts_at"))) == _START - timedelta(minutes=16)


def test_a_fault_at_a_level_crossing_keeps_its_name() -> None:
    # "Störung" alone is no cut-off "Störung an einem Bahnübergang" ...
    assert _cause_key("Störung") == "störung"
    # ... and WL's two wordings for that are one cause (17A, 06.07. and 14.07.2026).
    assert _shown(
        _wl("17A: Störung an einem Bahnübergang", "Nach einer Fahrtbehinderung kommt es zu unterschiedlichen Intervallen."),
        _wl("17A: Fahrtbehinderung Störung am Bahnübergang", "Fahrtbehinderung\nStörung am Bahnübergang", 1),
    ) == [("17A: Störung an einem Bahnübergang", "Nach einer Fahrtbehinderung kommt es zu unterschiedlichen Intervallen.")]


# ---------------- "Kein Betrieb" is one statement ----------------


@pytest.mark.parametrize(
    "title",
    [
        "31: Kein Betrieb zwischen Stammersdorf und Friedrich-Engels-Platz",
        "U4: Kein Betrieb ab Schwedenplatz",
        "38A: Derzeit kein Betrieb zwischen Kahlenberg und Leopoldsberg",
    ],
)
def test_kein_is_no_cause(title: str) -> None:
    # Until 29.12.2026 the split read "31: Kein" over "Betrieb zwischen …".
    assert _reason_and_fragment(title) is None
    assert _finish_reason_title(title, "", "", split=True) == (title, "")


def test_a_cause_in_front_of_kein_betrieb_still_splits() -> None:
    assert _reason_and_fragment("10: Fahrbahnschaden Kein Betrieb zwischen Hietzing und Unter St. Veit") == (
        "10: Fahrbahnschaden", "Kein Betrieb zwischen Hietzing und Unter St. Veit",
    )
    assert _reason_and_fragment("5: Stromstörung Betrieb zwischen Westbahnhof und Josefstädter Straße") == (
        "5: Stromstörung", "Betrieb zwischen Westbahnhof und Josefstädter Straße",
    )


def test_kein_is_no_cause_beside_the_works_of_the_line() -> None:
    # 31 in July and August 2026. The split of 03.12. made "31: Kein,
    # Gleisbauarbeiten" over "Kein: Betrieb zwischen …" of these texts.
    closed = "Kein Betrieb zwischen Stammersdorf und Friedrich-Engels-Platz"
    assert _shown(
        _wl(
            "31: Gleisbauarbeiten",
            "Linie 31: Betrieb nur zwischen Schottenring U und Friedrich-Engels-Platz. Grund: Gleisbauarbeiten im Bereich "
            "Floridsdorfer Brücke.", ends_at=_START + timedelta(days=50),
        ),
        _wl(f"31: {closed}", f"Gleisbauarbeiten\n{closed}", 4050),
    ) == [("31: Gleisbauarbeiten", f"Betrieb nur zwischen Schottenring und Friedrich-Engels-Platz; {closed}.")]


# ---------------- The display text beside WL's long message ----------------


_U2_CLOSED = "Die Linie U2 fährt derzeit nicht zwischen Rathaus und Schottenring."


@pytest.mark.parametrize(
    ("message", "text", "said"),
    [
        (
            "Kein Betrieb zw. Dresdner Straße und Nußdorfer Straße",
            "Die Linie U6 fährt derzeit nicht zwischen Nußdorfer Straße und Dresdner Straße. Grund: Polizeieinsatz.", True,
        ),
        (
            "Derzeit kein Betrieb zwischen Vorgartenstraße und Kaisermühlen",
            "Die Linie U1 fährt derzeit nicht zwischen Vorgartenstraße und Kaisermühlen-VIC.", True,
        ),
        ("Kein Betrieb zwischen Kagran und Aspern Nord", "Die Linien 25 und 26 fahren nicht zwischen Kagran und Aspern Nord.", True),
        # Another section, a longer one, or the rest of the line.
        ("Kein Betrieb zwischen Volkstheater und Schottenring", _U2_CLOSED, False),
        ("Kein Betrieb ab Schottenring", _U2_CLOSED, False),
        ("Kein Betrieb", _U2_CLOSED, False),
        ("Kein Betrieb zwischen Volkstheater und Schottenring", f"{_U2_CLOSED} Ersatz: Linie 1 ab Volkstheater.", False),
        ("Kein Betrieb zwischen Karlsplatz und Rathaus", "Ab Karlsplatz fährt die U2 nicht zwischen Rathaus und Schottenring.", False),
        # The display says more than the section.
        ("Kein Betrieb zwischen Rathaus und Schottenring, Linie 2 benutzen", _U2_CLOSED, False),
        # The line runs there, over one track (U2 on 06.06.2026), or the "nicht" is another sentence's.
        (
            "Kein Betrieb zwischen Museumsquartier und Karlsplatz",
            "Die Linie U2 fährt derzeit zwischen den Stationen Karlsplatz und Museumsquartier über Gleis 1.", False,
        ),
        (
            "Kein Betrieb zwischen Rathaus und Schottenring",
            "Die Linie U2 fährt zwischen Rathaus und Schottenring über Gleis 2. Die Station Schottentor wird nicht eingehalten.", False,
        ),
        # The line runs, but not every few minutes.
        (
            "Kein Betrieb zwischen Rathaus und Schottenring",
            "Die Linie U2 fährt derzeit nicht in regelmäßigen Intervallen zwischen Rathaus und Schottenring.", False,
        ),
        # Service, not its absence.
        ("Betrieb zwischen Rathaus und Schottenring", _U2_CLOSED, False),
    ],
)
def test_which_closure_the_text_has_said(message: str, text: str, said: bool) -> None:
    assert _closure_said(message, text) is said

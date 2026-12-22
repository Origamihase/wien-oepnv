"""A WL stop or street name with one slip of the keyboard (KI-Wächter #2226, #2260 and #2266)."""

from __future__ import annotations

from typing import Any

import pytest

from src.feed_build import wl_name_typos
from src.feed_build.cache_filters import _post_filter_wl
from src.feed_build.wl_name_typos import repair_name_slips, repair_stray_accents, repair_wl_typos, stop_names


def _entry(name: str, *lines: str, wl: bool = True) -> dict[str, Any]:
    return {"name": f"Wien {name}", "wl_stops": [{"name": name}] if wl else [], "wl_lines": list(lines)}


# Stops as data/stations.json holds them, a few of them, so that no refresh of the directory reaches these tests.
_ENTRIES = [
    _entry("Hans-Mandl-Berufsschule", "59A", "63A", "N8"),
    _entry("Enkplatz U, Grillgasse", "11", "15A"),
    _entry("Patrizigasse", "29A"),
    _entry("Julius-Raab-Platz", "1", "2"),
    _entry("Karlsplatz U", "1", "62", "66A"),
    _entry("Schwarzenbergplatz", "2", "71", "D"),
    _entry("Fickeysstraße", "11", "71"),
    _entry("Währinger Gürtel", "37", "38"),
    _entry("Quartier Belvedere S", "18", "D", "O"),
    _entry("Hütteldorfer Straße U", "10", "49"),
    _entry("Lange Gasse", "43", "44"),
    _entry("Schlickgasse", "1", "D"),
    _entry("Atzgersdorf, Ziedlergasse", "58A", "64A"),
    _entry("Stiegengasse", "57A"),
    _entry("Stiegergasse", "12A", "57A"),
    _entry("Rennweg S", "71", "O"),
    _entry("Linzer Straße", "52"),
    _entry("Stadion U", "U2"),
    _entry("Hohe Warte", "37"),
    _entry("Alte Donau U", "20A"),
    _entry("Bischofgasse", "17A"),
    _entry("Bischoffgasse", "10A", "63A"),
    _entry("Hütteldorf", "49", wl=False),
]


@pytest.fixture(autouse=True)
def _directory(monkeypatch: pytest.MonkeyPatch) -> None:
    names = stop_names(_ENTRIES)
    monkeypatch.setattr(wl_name_typos, "_directory", lambda: names)


@pytest.mark.parametrize(
    ("line", "written", "right"),
    [
        # One of two equal letters is missing: #2266, #2226 and WL's texts since May.
        ("63A", "Schadhafter Pkw\nBetrieb ab Hans-Mandl-Berufschule", "Schadhafter Pkw\nBetrieb ab Hans-Mandl-Berufsschule"),
        ("11", "Schadhafter Zug\nBetrieb ab Grillgase", "Schadhafter Zug\nBetrieb ab Grillgasse"),
        ("29A", "Busse halten Patrizigase 2", "Busse halten Patrizigasse 2"),
        # A letter is typed twice, the second letter is a capital.
        ("37", "Betrieb ab Scchwarzenbergplatz", "Betrieb ab Schwarzenbergplatz"),
        ("6", "Betrieb ab FIckeysstraße", "Betrieb ab Fickeysstraße"),
        # Any other letter is missing, at a stop of the item's own line.
        ("1", "Betrieb ab Julis-Raab-Platz", "Betrieb ab Julius-Raab-Platz"),
        ("38", "Züge halten Währinger Gütel 164", "Züge halten Währinger Gürtel 164"),
        ("D", "Betrieb ab Quatier Belvedere S", "Betrieb ab Quartier Belvedere S"),
        ("49", "Betrieb ab Hütteldorer Straße", "Betrieb ab Hütteldorfer Straße"),
        # Two neighbours are swapped, at a stop of the item's own line.
        ("66A", "Betrieb ab Kalrsplatz U", "Betrieb ab Karlsplatz U"),
        ("37", "Züge halten Währigner Gürtel 164", "Züge halten Währinger Gürtel 164"),
    ],
)
def test_a_name_with_one_slip_reads_as_in_the_directory(line: str, written: str, right: str) -> None:
    assert repair_name_slips(written, [line]) == right
    assert repair_name_slips(right, [line]) == right


@pytest.mark.parametrize("text", ["Schickgasse", "Zeidlergasse", "Julis-Raab-Platz", "Kalrsplatz", "Lang Gasse"])
def test_a_missing_or_swapped_letter_needs_a_stop_of_the_own_line(text: str) -> None:
    # Schickgasse (92A) and Zeidlergasse are streets of their own, one slip away from Schlickgasse and Ziedlergasse.
    assert repair_name_slips(text, ["92A"]) == text
    assert repair_name_slips(text) == text


def test_a_halved_or_doubled_letter_counts_on_every_line() -> None:
    assert repair_name_slips("Umleitung über Grillgase und Schwarzenbergplaatz") == (
        "Umleitung über Grillgasse und Schwarzenbergplatz"
    )


@pytest.mark.parametrize(
    "text",
    [
        "Station Karlsplatz",  # a wrong letter: another word than Stadion
        "Dennweg",  # and another street than Rennweg
        "Lainzer Straße",  # an additional letter: another street than Linzer Straße
        "Auf der Hohen Warte",
        "Innozenz-Lang-Gasse",  # a longer name than Lange Gasse
        "Lang-Gasse-Siedlung",
        "Abgase und Gase",
        "HÜTTELDORFER STRASSE",
        "Alte Donau",
        "Bischofgasse",  # a stop of its own, one slip away from the stop Bischoffgasse
        "Bischoffgasse",
        "Hans, Mandl und Berufschule",  # other words between
        "Währinger: Gütel",  # and other marks
        "Rennwg",  # a name under eight letters
        "Grillgasser",
        "Betrieb ab Hüteldorf",  # no WL stop, no street word
    ],
)
def test_other_names_and_words_stay(text: str) -> None:
    lines = {line for entry in _ENTRIES for line in entry["wl_lines"]}
    assert repair_name_slips(text, lines) == text


def test_two_possible_names_change_nothing() -> None:
    assert repair_name_slips("Stiegegasse 3", ["57A"]) == "Stiegegasse 3"
    assert repair_name_slips("Stiegegasse 3", ["12A"]) == "Stiegergasse 3"


def test_umlauts_as_entities_count_and_links_stay() -> None:
    written = '<p>H&uuml;tteldorer Stra&szlig;e,&nbsp;<a href="/plan/Grillgase.pdf">Grillgase</a></p>'
    assert repair_name_slips(written, ["49"]) == (
        '<p>Hütteldorfer Stra&szlig;e,&nbsp;<a href="/plan/Grillgase.pdf">Grillgasse</a></p>'
    )
    assert repair_name_slips("Plan: https://example.org/Grillgase.pdf") == "Plan: https://example.org/Grillgase.pdf"


def test_the_feed_filter_repairs_title_and_text_with_the_items_own_lines() -> None:
    def item(title: str, description: str) -> dict[str, Any]:
        return {"source": "Wiener Linien", "category": "Störung", "title": title, "description": description}

    ticker = item("1: Schadhafter Zug Betrieb ab Julis-Raab-Platz", "Schadhafter Zug\nBetrieb ab Julis-Raab-Platz")
    other = item("92A: Umleitung Schickgasse", "Umleitung über Schickgasse")
    repaired, kept = _post_filter_wl([ticker, other])
    assert repaired["title"] == "1: Schadhafter Zug Betrieb ab Julius-Raab-Platz"
    assert repaired["description"] == "Schadhafter Zug\nBetrieb ab Julius-Raab-Platz"
    assert (kept["title"], kept["description"]) == (other["title"], other["description"])


def test_a_stray_accent_inside_a_word_goes() -> None:
    # WL's ticker of 11.12.2026 (KI-Wächter, issue #2260).
    assert repair_wl_typos("O: Rettungseinsatz Züge ha´lten bei Linie 11") == (
        "O: Rettungseinsatz Züge halten bei Linie 11"
    )
    assert repair_stray_accents("ha`lten") == "halten"


def test_accents_outside_words_and_apostrophes_stay() -> None:
    for text in ("Josef's Garten", "Zeichen ´ allein", "Linie 5´", "´Anfang"):
        assert repair_stray_accents(text) == text

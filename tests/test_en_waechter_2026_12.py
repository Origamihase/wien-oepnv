"""English forms from the KI-Wächter issues of 14.11.-02.12.2026 (#2216-#2241)."""

from __future__ import annotations

import re

from src.feed.glossary import _GLOSSARY_BASE
from src.feed_build.en_repairs import _english_weekdays_capitalised
from src.feed_build.station_name_forms import _wl_stop_names
from src.feed_build.pretranslate import _normalise_for_translation


def test_the_route_of_a_line_is_adjusted() -> None:
    # 68A, 21.11.-01.12.2026: "… is adapted to the lines of the 68A line".
    text = "Die Linienführung der Linie 68A wird im Bereich der Filmteichstraße angepasst."
    assert _normalise_for_translation(text) == (
        "Die Linienführung der Linie 68A wird angepasst im Bereich der Filmteichstraße."
    )
    assert _GLOSSARY_BASE["Linienführung"] == "route"
    assert _GLOSSARY_BASE["wird angepasst"] == "is adjusted"
    assert _GLOSSARY_BASE["Geänderte Linienführung"] == "changed route"


def test_words_that_stayed_german_are_in_the_glossary() -> None:
    assert _GLOSSARY_BASE["Endhaltestelle Linie"] == "terminus of line"
    assert _GLOSSARY_BASE["Krankenhauseinfahrt"] == "the hospital entrance"
    assert _GLOSSARY_BASE["Beschädigte Fahrbahn"] == "damaged road"
    assert _GLOSSARY_BASE["im Netz"] == "across the network"
    assert _GLOSSARY_BASE["Örtliche Umleitung wegen"] == "local diversion due to"


def test_a_stop_not_kept_with_an_adverb_reads_does_not_stop() -> None:
    # U6, 22.11.2026: "The U6 line is currently unable to comply with …".
    text = "Die Linie U6 kann derzeit die Station Jägerstraße nicht einhalten."
    assert _normalise_for_translation(text) == "Die Linie U6 hält derzeit nicht in der Station Jägerstraße."


def test_the_day_period_goes_before_an_english_month() -> None:
    assert _english_weekdays_capitalised("on 8. December there are") == "on 8 December there are"
    assert _english_weekdays_capitalised("from 1. Haidequerstraße on 27.09.2026") == (
        "from 1. Haidequerstraße on 27.09.2026"
    )


def test_a_wl_stop_with_a_space_for_its_hyphen_is_shielded() -> None:
    # 8A, 16.-24.11.2026: "Küniglberg, ORF Zentrum" read "ORF Centre".
    entry = {"wl_stops": [{"name": "Küniglberg, ORF-Zentrum"}]}
    forms = _wl_stop_names(entry)
    assert {"Küniglberg, ORF-Zentrum", "Küniglberg, ORF Zentrum"} <= forms
    assert not any(re.search(r"\s-|-\s", form) for form in forms)

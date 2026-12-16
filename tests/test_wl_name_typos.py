"""A WL street name missing one of its double letters (KI-Wächter #2226, 24.11.2026)."""

from __future__ import annotations

import re

import pytest

from src.feed_build import wl_name_typos
from src.feed_build.wl_name_typos import dropped_double_letter_forms, repair_dropped_double_letters

# Names as the station directory writes them.
_NAMES = ["Enkplatz U, Grillgasse", "Grillgasse S", "Patrizigasse", "Lannesstraße", "Wien Hütteldorf", "Gase"]


@pytest.fixture(autouse=True)
def _directory(monkeypatch: pytest.MonkeyPatch) -> None:
    forms = dropped_double_letter_forms(_NAMES)
    pattern = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(forms, key=len, reverse=True))) + r")\b")
    monkeypatch.setattr(wl_name_typos, "_directory_forms", lambda: (forms, pattern))


def test_the_forms_halve_one_double_letter_of_a_street() -> None:
    forms = dropped_double_letter_forms(_NAMES)
    assert forms["Grillgase"] == forms["Grilgasse"] == "Grillgasse"
    assert forms["Lannestraße"] == "Lannesstraße"
    # No street word: "Wien Hütteldorf" gives no form.
    assert not any(street.startswith("Hüt") for street in forms.values())


def test_the_display_ticker_reads_grillgasse() -> None:
    assert repair_dropped_double_letters("Schadhafter Zug\nBetrieb ab Grillgase") == (
        "Schadhafter Zug\nBetrieb ab Grillgasse"
    )
    assert repair_dropped_double_letters("Busse halten Patrizigase 2") == "Busse halten Patrizigasse 2"


def test_real_words_and_correct_names_stay() -> None:
    for text in ("Abgase und Gase", "Betrieb ab Grillgasse", "Grillgasser"):
        assert repair_dropped_double_letters(text) == text


def test_a_stray_accent_inside_a_word_goes() -> None:
    # WL's ticker of 11.12.2026 (KI-Wächter, issue #2260).
    assert wl_name_typos.repair_wl_typos("O: Rettungseinsatz Züge ha´lten bei Linie 11") == (
        "O: Rettungseinsatz Züge halten bei Linie 11"
    )
    assert wl_name_typos.repair_stray_accents("ha`lten") == "halten"


def test_accents_outside_words_and_apostrophes_stay() -> None:
    for text in ("Josef's Garten", "Zeichen ´ allein", "Linie 5´", "´Anfang"):
        assert wl_name_typos.repair_stray_accents(text) == text

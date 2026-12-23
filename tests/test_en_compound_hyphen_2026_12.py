"""English writes "ÖBB-Bauarbeiten" in two words, "ÖBB construction works".

The glossary replaces "Bauarbeiten" on its own, and the hyphen of the German
compound stayed in front of the English term: "80A: ÖBB-construction works" (EN
feed since 20.10.2026), "due to the ÖBB S-Bahn-closure" (WL, autumn 2026),
"S80: ÖBB-replacement bus" (26.09.2026, then fixed for that one word).

The rule works behind the translation model (``_unmask_entities``). In front of
it, the model took the name before the hyphen for prose: "Westbahn-Sperre"
became "West Railway closure" (real model, 2026-12-22).
"""

from __future__ import annotations

from typing import Any

import pytest

from src import build_feed
from src.build_feed import (
    _apply_domain_glossary,
    _mask_entities,
    _render_label_record,
    _translate_text_attempt,
    _unmask_entities,
)
from tests._conftest.build_feed_bindings import setattr_all


def _without_the_model(text: str) -> str:
    """*text* with glossary terms in English and everything else as WL wrote it."""
    glossed, terms = _apply_domain_glossary(text, source="Wiener Linien", category="Störung")
    masked, names = _mask_entities(glossed)
    return _unmask_entities(masked, {**terms, **names})


@pytest.mark.parametrize(
    ("german", "english"),
    [
        ("80A: ÖBB-Bauarbeiten", "80A: ÖBB construction works"),
        ("aufgrund der ÖBB S-Bahn-Sperre zwischen", "aufgrund der ÖBB S-Bahn closure zwischen"),
        ("S80: ÖBB-Ersatzbus", "S80: ÖBB replacement bus"),
        ("WLB-Verkehrsunfall", "WLB traffic accident"),
        ("U4-Ersatzverkehr", "U4 replacement service"),
        ("REX 6-Bauarbeiten", "REX 6 construction works"),
        ("Linie 13-Ersatzbus", "Linie 13 replacement bus"),
        ("Karlsplatz-Sperre", "Karlsplatz closure"),
    ],
)
def test_a_glossary_term_behind_a_hyphen_is_a_word_of_its_own(german: str, english: str) -> None:
    assert _without_the_model(german) == english


@pytest.mark.parametrize(
    ("german", "english"),
    [
        # A range or a label: no compound.
        ("Höhe Nr. 5-Nr. 7", "Höhe No. 5-No. 7"),
        ("Gleis 1-Gleis 2", "track 1-track 2"),
        ("20:00-Betriebsschluss", "20:00-end of service"),
        ("Betriebsbeginn-Betriebsschluss", "Betriebsbeginn-end of service"),
        ("Von: Oper-Nach: Karlsplatz", "From: Oper-To: Karlsplatz"),
        # A dash between two thoughts, and the second half of a pair.
        ("Karlsplatz - Sperre", "Karlsplatz - closure"),
        ("Karlsplatz -Sperre", "Karlsplatz -closure"),
        ("Haltestellenverlegung bzw. -auflassung", "stop relocation or closure"),
        # No glossary term behind the hyphen.
        ("zwischen Karlsplatz-Praterstern", "zwischen Karlsplatz-Praterstern"),
        ("S-Bahn-Stammstrecke", "S-Bahn-Stammstrecke"),
        ("Küniglberg, ORF-Zentrum", "Küniglberg, ORF-Zentrum"),
        ("Montag-Freitag, ON 27b-27c", "Montag-Freitag, ON 27b-27c"),
    ],
)
def test_every_other_hyphen_stays(german: str, english: str) -> None:
    assert _without_the_model(german) == english


def test_the_reason_of_a_label_record() -> None:
    record = "Voraussichtliche Dauer: 16:30 Uhr. Grund: ÖBB-Bauarbeiten"
    assert _render_label_record(record, source="Wiener Linien", category="Störung") == (
        "Expected duration: 16:30. Reason: ÖBB construction works"
    )


def test_the_model_still_sees_the_hyphen(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def _model(text: str, **_kw: Any) -> list[dict[str, str]]:
        seen.append(text)
        english = text.replace("Wegen der ", "Due to the ").replace(" wird die Linie ", ", line ")
        return [{"translation_text": english.replace(" umgeleitet.", " is redirected.")}]

    setattr_all(monkeypatch, build_feed, "_get_translation_pipeline", lambda: _model)
    english = _translate_text_attempt(
        "Wegen der Westbahn-Sperre wird die Linie 52 umgeleitet.", source="Wiener Linien", category="Störung"
    )
    assert english == "Due to the Westbahn closure, line 52 is redirected."
    assert any("Westbahn-XGLO" in text for text in seen), seen


def test_the_title_cached_with_the_hyphen_is_translated_again(monkeypatch: pytest.MonkeyPatch) -> None:
    def _never(text: str, **_kw: Any) -> list[dict[str, str]]:
        raise AssertionError(f"nothing left for the model: {text!r}")

    setattr_all(monkeypatch, build_feed, "_get_translation_pipeline", lambda: _never)
    base = build_feed.FormattedContent(
        guid="g",
        link="https://example.invalid/",
        title_cdata="80A: ÖBB-Bauarbeiten",
        desc_text_truncated="",
        desc_cdata="",
        raw_desc="",
        title_out="80A: ÖBB-Bauarbeiten",
        desc_html="",
    )
    ident = "wl|80A|x"
    state: dict[str, dict[str, Any]] = {
        ident: {"translations": {"epoch": 37, "en": {"title": "80A: ÖBB-construction works"}}}
    }
    out = build_feed._apply_lang_overlay(base, "", "", ident, "en", state, source="Wiener Linien", category="Hinweis")
    assert out.title_out == "80A: ÖBB construction works"
    assert state[ident]["translations"]["en"]["title"] == "80A: ÖBB construction works"

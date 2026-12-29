"""The 60A of 29.12.2026 (KI-Wächter issue #2285) and what its check brought up.

WL sent "Die Linie 60A wird über die Maurer Lange Gasse und Rodauner Straße
umgeleitet. Voraussichtliche Dauer: 13:45 Uhr Grund dafür ist ein
Polizeieinsatz." The German feed ran the two last sentences together, the
English one read "redirected via the Lange Gasse and Rodauner Straße masons.
Expected until 13:45 Grund dafür ist ein police operation."
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, cast

import pytest

from src import build_feed
from src.feed_build.cache_filters import _post_filter_wl
from src.feed_build.en_templates import _WL_SENTENCE_SPLIT_RE
from src.feed_types import FeedItem
from tests._conftest.build_feed_bindings import setattr_all

pytestmark = pytest.mark.usefixtures("time_line_today")

_WL = "Wiener Linien"
_ITEM = {
    "source": _WL,
    "category": "Störung",
    "title": "60A: Polizeieinsatz",
    "description": (
        "Die Linie 60A wird über die Maurer Lange Gasse und Rodauner Straße umgeleitet. "
        "Voraussichtliche Dauer: 13:45 Uhr Grund dafür ist ein Polizeieinsatz."
    ),
    "guid": "t",
    "link": "",
}


@pytest.fixture
def model(monkeypatch: Any) -> list[str]:
    """An echo model with a few words of English, recording its inputs."""
    seen: list[str] = []
    words = {
        "Wegen ": "Due to ", "Deshalb ": "Therefore, ", "Die Linie": "The line",
        "Grund dafür ist ein": "The reason for this is a", "Grund dafür sind": "The reason for this is",
    }

    def pipe(text: str, **_kwargs: Any) -> list[dict[str, str]]:
        seen.append(text)
        for german, english in words.items():
            text = text.replace(german, english)
        return [{"translation_text": text}]

    setattr_all(monkeypatch, build_feed, "_get_translation_pipeline", lambda: pipe)
    return seen


def test_the_german_text_has_its_full_stop_back() -> None:
    (item,) = _post_filter_wl([dict(_ITEM)])
    formatted = build_feed._format_item_content(
        cast(FeedItem, item),
        ident="t",
        starts_at=datetime(2099, 12, 29, 11, 44, tzinfo=UTC),
        ends_at=datetime(2099, 12, 29, 12, 44, tzinfo=UTC),
    )
    assert formatted.desc_text_truncated.split(" [", 1)[0] == (
        "Die Linie 60A wird über die Maurer Lange Gasse und Rodauner Straße umgeleitet. "
        "Voraussichtlich bis 13:45 Uhr. Grund dafür ist ein Polizeieinsatz."
    )


def test_the_english_text_keeps_the_street_and_reads_in_sentences(model: list[str]) -> None:
    out = build_feed._translate_text_attempt(
        "Die Linie 60A wird über die Maurer Lange Gasse und Rodauner Straße umgeleitet. "
        "Voraussichtlich bis 13:45 Uhr. Grund dafür ist ein Polizeieinsatz.",
        source=_WL,
    )
    assert out is not None
    assert "Maurer Lange Gasse und Rodauner Straße" in out
    assert out.endswith("Expected until 13:45. The reason for this is a police operation.")
    # The street reached the model behind a placeholder, the record not at all.
    assert not any("Maurer" in text or "Voraussichtlich" in text for text in model)


def test_a_record_closes_with_the_reason_in_the_plural_too(model: list[str]) -> None:
    out = build_feed._translate_text_attempt(
        "Kein Betrieb ab Augasse. Voraussichtlich bis Betriebsschluss. Grund dafür sind Bauarbeiten.", source=_WL
    )
    assert out is not None
    assert out.endswith("Expected until end of service. The reason for this is construction works.")
    assert not any("Voraussichtlich" in text for text in model)


def test_no_article_in_front_of_the_street() -> None:
    assert build_feed._drop_article_before_street(
        "Line 60A is redirected via the Maurer Lange Gasse and the Breite Gasse."
    ) == "Line 60A is redirected via Maurer Lange Gasse and Breite Gasse."


@pytest.mark.parametrize(
    ("german", "english"),
    [
        # "The disruption lasts from expected to 23:30." until the check of #2285.
        ("Die Störung dauert voraussichtlich bis 23:30 Uhr.", "The disruption is expected to last until 23:30."),
        ("Die Störung dauert voraussichtlich bis 16 Uhr.", "The disruption is expected to last until 16:00."),
        ("Die Störung dauert voraussichtlich bis 14:00 Uhr .", "The disruption is expected to last until 14:00."),
        (
            "Die Störung dauert voraussichtlich bis ca. 22:00 Uhr.",
            "The disruption is expected to last until approx. 22:00.",
        ),
        (
            "Die Störung dauert voraussichtlich bis Betriebsschluss.",
            "The disruption is expected to last until end of service.",
        ),
        (
            "Die Störung dauert voraussichtlich bis Ende August.",
            "The disruption is expected to last until end of August.",
        ),
        (
            "Die Störung dauert voraussichtlich bis 7. September 2026.",
            "The disruption is expected to last until 7 September 2026.",
        ),
        (
            "Die Störung dauert voraussichtlich bis 1. November 2026 Betriebsschluss.",
            "The disruption is expected to last until 1 November 2026 end of service.",
        ),
        ("Dauer voraussichtlich bis 22:30 Uhr.", "Expected until 22:30."),
    ],
)
def test_the_expected_end_as_a_sentence_is_written_out(model: list[str], german: str, english: str) -> None:
    assert build_feed._translate_text_attempt(german, source=_WL) == english
    assert model == []


def test_the_sentences_around_the_expected_end_go_through_the_model(model: list[str]) -> None:
    out = build_feed._translate_text_attempt(
        "Die Linie 43A wird umgeleitet. Die Störung dauert voraussichtlich bis 31. August. "
        "Grund dafür ist ein Polizeieinsatz.",
        source=_WL,
    )
    assert out == (
        "Line 43A wird umgeleitet. The disruption is expected to last until 31 August. "
        "The reason for this is a police operation."
    )
    assert len(model) == 2


@pytest.mark.parametrize(
    "german",
    [
        "Die Störung dauert voraussichtlich bis zum Abschluss der Arbeiten.",
        "Die Störung dauert voraussichtlich bis 23:30 Uhr und betrifft auch die Linie 5.",
        "Die Sperre dauert voraussichtlich bis 23:30 Uhr.",
    ],
)
def test_any_other_end_keeps_the_ordinary_path(model: list[str], german: str) -> None:
    build_feed._translate_text_attempt(german, source=_WL)
    assert len(model) == 1


def test_the_expected_end_is_wls_sentence_only(model: list[str]) -> None:
    build_feed._translate_text_attempt("Die Störung dauert voraussichtlich bis 23:30 Uhr.", source="ÖBB")
    assert len(model) == 1


def test_a_date_does_not_cut_a_wegen_sentence_in_two(model: list[str]) -> None:
    # 34A, April to June 2026: "line 34A will be up to 03. June 2026,
    # approximately 17:00 redirected."
    build_feed._translate_text_attempt(
        "Wegen Bauarbeiten im Bereich Prager Straße wird die Linie 34A bis 03. Juni 2026, "
        "etwa 17:00 Uhr umgeleitet.",
        source=_WL,
    )
    (main,) = [text for text in model if text.startswith("Deshalb ")]
    assert "umgeleitet." in main


def test_a_house_number_still_ends_a_sentence() -> None:
    text = "Umleitung ab Prager Straße 2. Haltestellen entfallen. Offen bis 3. Mai 2027. Ende."
    assert _WL_SENTENCE_SPLIT_RE.split(text) == [
        "Umleitung ab Prager Straße 2.", "Haltestellen entfallen.", "Offen bis 3. Mai 2027.", "Ende.",
    ]

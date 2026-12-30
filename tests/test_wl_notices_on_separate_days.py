"""Two WL notices of one day each stay two items on different days, also on consecutive days (2026-12-30).

On 29.12.2026 WL announced two demonstrations on the Ring: Friday
01.01.2027 from 12:45 to 15:00 (N20261229-0001) and Saturday 02.01.2027
from 14:00 to 16:00 (N20261229-0002), both for the lines D, 1, 2 and 71.
The bundling of ``wl_fetch.fetch_events`` joined them into one notice from
01.01. 00:00 to 02.01. 16:00 with the first title and text ("Demonstration
am 01.01.2027 … [Ab Fr 01.01.2027 bis Sa 02.01.2027]"). The feed's own
merge did the same with notices of overlapping lines: "Demonstration am
09.10.2026, 10.10.2026" and "1/2/71/D/1A/2A/3A: Demonstration … [Ab Sa
28.11. bis So 29.11.]" with Saturday's detours (``src/providers/wl_phases.py``,
``src/feed/merge_items.py``). On Friday 27.11. at 17:30 that notice had
also taken WL's live disruption of Friday's demonstration and read "[Seit
heute]" with Saturday's detours. Operator decision 2026-12-30: one notice
for each day, and a notice of one day takes only a disruption of that day.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from types import TracebackType
from typing import Any, Literal, cast
from zoneinfo import ZoneInfo

import pytest

from src.build_feed import _assemble_feed_items
from src.feed.merge import deduplicate_fuzzy
from src.feed.merge_items import _may_merge
from src.feed_types import FeedItem
from src.providers.wl_phases import on_separate_days

VIENNA = ZoneInfo("Europe/Vienna")
_MONTHS = ("Jänner", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")
_WEEKDAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")


def _at(text: str) -> datetime:
    return datetime.fromisoformat(text)


def _period(start: str, end: str | None) -> dict[str, Any]:
    return {"starts_at": _at(start), "ends_at": _at(end) if end else None}


@pytest.mark.parametrize(
    ("a", "b", "apart"),
    [
        # Friday and Saturday afternoon: two days.
        (("2027-01-01T00:00:00+01:00", "2027-01-01T15:00:00+01:00"), ("2027-01-02T00:00:00+01:00", "2027-01-02T16:00:00+01:00"), True),
        # One day: the same day joins as before.
        (("2027-01-01T00:00:00+01:00", "2027-01-01T15:00:00+01:00"), ("2027-01-01T12:00:00+01:00", "2027-01-01T18:00:00+01:00"), False),
        # An end at midnight belongs to the day before.
        (("2027-01-01T00:00:00+01:00", "2027-01-02T00:00:00+01:00"), ("2027-01-02T00:00:00+01:00", "2027-01-02T16:00:00+01:00"), True),
        # A night from 22:00 to 05:00 spans two days: works phases keep their day of slack.
        (("2027-01-01T22:00:00+01:00", "2027-01-02T05:00:00+01:00"), ("2027-01-02T22:00:00+01:00", "2027-01-03T05:00:00+01:00"), False),
        # Works over weeks beside one day.
        (("2026-12-01T00:00:00+01:00", "2027-01-01T23:59:00+01:00"), ("2027-01-02T00:00:00+01:00", "2027-01-02T16:00:00+01:00"), False),
        # No end: open, as before.
        (("2027-01-01T00:00:00+01:00", None), ("2027-01-02T00:00:00+01:00", "2027-01-02T16:00:00+01:00"), False),
        # The day is Vienna's: 23:30 UTC on 01.01. is 02.01. in Vienna.
        (("2027-01-01T23:30:00+00:00", "2027-01-02T15:00:00+01:00"), ("2027-01-02T00:00:00+01:00", "2027-01-02T16:00:00+01:00"), False),
    ],
)
def test_on_separate_days(a: tuple[str, str | None], b: tuple[str, str | None], apart: bool) -> None:
    assert on_separate_days(_period(*a), _period(*b)) is apart
    assert on_separate_days(_period(*b), _period(*a)) is apart


class _Session:
    headers: dict[str, str] = {}

    def __enter__(self) -> _Session:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:
        return False


def _fetch(monkeypatch: pytest.MonkeyPatch, news: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from src.providers import wl_fetch

    monkeypatch.setattr(wl_fetch, "_fetch_traffic_infos", lambda *a, **kw: [])
    monkeypatch.setattr(wl_fetch, "_fetch_news", lambda *a, **kw: list(news))
    monkeypatch.setattr(wl_fetch, "session_with_retries", lambda *a, **kw: _Session())
    return wl_fetch.fetch_events()


def _day(offset: int) -> datetime:
    today = datetime.now(VIENNA).replace(hour=0, minute=0, second=0, microsecond=0)
    return today + timedelta(days=offset)


def _demonstration(day: datetime, published: datetime, where: str, begin: str, until: int) -> dict[str, Any]:
    """WL's notice of a demonstration on *day* until *until* o'clock (shape of N20261229-0001/-0002)."""
    period = f"{_WEEKDAYS[day.weekday()]}, {day.day:02d}. {_MONTHS[day.month - 1]} {day.year}, von {begin} Uhr bis {until}:00 Uhr."
    return {
        "title": f"D, 1, 2, 71: Demonstration am {day:%d.%m.%Y}",
        "description": (
            f"<h2>Demonstration</h2><p>Wegen einer Demonstration {where} kann es zu Verkehrsmaßnahmen kommen.</p>"
            f"<p><strong><u>Zeitraum:</u></strong><br>{period}</p><p><strong><u>Maßnahmen:</u></strong><br>"
            "Da keine Angaben zum Umfang der Demonstration vorliegen, kann nicht mit Sicherheit gesagt werden, "
            "ob und welche Verkehrsmaßnahmen getroffen werden müssen.</p>"
        ),
        "time": {"start": published.isoformat(), "end": day.replace(hour=until).isoformat()},
        "relatedLines": ["1", "2", "D", "71"],
        "attributes": {},
    }


def test_two_demonstrations_on_consecutive_days_stay_two_notices(monkeypatch: pytest.MonkeyPatch) -> None:
    friday, saturday = _day(2), _day(3)
    news = [
        _demonstration(friday, _day(-1), "auf der Ringstraße und am Rennweg", "12:45", 15),
        _demonstration(saturday, _day(-1), "im Bereich des Rings", "14:00", 16),
    ]
    events = sorted(_fetch(monkeypatch, news), key=lambda e: e["starts_at"])
    assert [(e["starts_at"], e["ends_at"]) for e in events] == [
        (friday, friday.replace(hour=15)),
        (saturday, saturday.replace(hour=16)),
    ]
    assert [e["title"].split(": ", 1)[1] for e in events] == [
        f"Demonstration am {friday:%d.%m.%Y}",
        f"Demonstration am {saturday:%d.%m.%Y}",
    ]
    assert "Rennweg" in events[0]["description"] and "Bereich des Rings" in events[1]["description"]
    assert len({e["guid"] for e in events}) == 2


def _wl(title: str, description: str, start: str, end: str | None, category: str = "Hinweis") -> dict[str, Any]:
    guid = f"wl|{category.casefold()}|{title}|{start}"
    return {
        "source": "Wiener Linien",
        "category": category,
        "title": title,
        "description": description,
        "guid": guid,
        "_identity": guid,
        "pubDate": _at(start),
        "starts_at": _at(start),
        "ends_at": _at(end) if end else None,
    }


def _announced_after(day: str) -> Callable[[Mapping[str, Any]], bool]:
    cutoff = _at(day)
    return lambda it: bool(it["starts_at"] > cutoff)


_SATURDAY = _wl(
    "1/2/71/D/1A/2A/3A: Demonstration",
    "<h2>Demonstration</h2><p>Wegen einer Demonstration in der inneren Stadt kommt es zu Verkehrsmaßnahmen.</p>"
    "<p>Linie D: Umleitung in beiden Richtungen zwischen Schwarzenbergplatz und Börse über Stubentor U.</p>",
    "2026-11-28T00:00:00+01:00", "2026-11-28T18:30:00+01:00",
)
_SUNDAY = _wl(
    "1/2/71/D: Demonstration",
    "<h2>Demonstration</h2><p>Wegen einer Demonstration am Ring kommt es zu Verkehrsmaßnahmen.</p>",
    "2026-11-29T00:00:00+01:00", "2026-11-29T18:00:00+01:00",
)


def test_fuzzy_merge_keeps_two_demonstrations_of_two_days_apart() -> None:
    # 27.11.2026 22:30 Vienna time (Friday, preview to Monday): before, one
    # notice "[Ab Sa 28.11. bis So 29.11.]" with Saturday's detours.
    merged = deduplicate_fuzzy([dict(_SATURDAY), dict(_SUNDAY)], announced=_announced_after("2026-11-30T23:59:59+01:00"))
    assert sorted(it["title"] for it in merged) == ["1/2/71/D/1A/2A/3A: Demonstration", "1/2/71/D: Demonstration"]
    assert _may_merge(0.57, _SATURDAY, _SUNDAY) is False


def test_fuzzy_merge_still_joins_notices_of_one_day_and_works_over_days() -> None:
    same_day = dict(_SUNDAY, title="1/2/71/D/1A: Demonstration", guid="x", _identity="x")
    assert len(deduplicate_fuzzy([dict(_SUNDAY), same_day])) == 1
    works = _wl("1/2/71/D: Gleisbauarbeiten", "Wegen Gleisbauarbeiten Umleitung.", "2026-11-02T00:00:00+01:00", "2026-11-28T23:59:00+01:00")
    later = _wl("1/2/71: Gleisbauarbeiten", "Wegen Gleisbauarbeiten Umleitung.", "2026-11-29T00:00:00+01:00", "2026-11-29T18:00:00+01:00")
    assert len(deduplicate_fuzzy([works, later])) == 1
    # A disruption of the notice's own day still goes up in it (a planned
    # measure, operator decision 2026-11-03), and works over days keep the
    # works' ticker of the day before.
    live = _wl("1/2/71/D: Demonstration", "Linie D: Umleitung.", "2026-11-28T13:40:00+01:00", None, "Störung")
    assert _may_merge(0.57, _SATURDAY, live) is True
    ticker = _wl("1/2/71/D: Gleisbauarbeiten", "Linie D: Umleitung.", "2026-11-01T22:00:00+01:00", None, "Störung")
    assert _may_merge(1.0, works, ticker) is True
    # Two disruptions are no notices: the rule leaves them alone.
    other = _wl("1/2/71: Demonstration", "Linie 1: Umleitung.", "2026-11-27T12:00:00+01:00", None, "Störung")
    assert _may_merge(0.75, live, other) is True


_FRIDAY_LIVE = _wl(
    "1/2/71/D: Demonstration",
    "Linie 1:Umleitung in Richtung Stefan-Fadinger-PlatzWende über Börse und Umleitung bis Resselgasse"
    "über Schwedenplatz U und Schwarzenbergplatz.",
    "2026-11-27T17:23:00+01:00", None, "Störung",
)


@pytest.mark.parametrize("start", ["2026-11-27T17:23:00+01:00", "2026-11-29T09:00:00+01:00", "2026-11-27T23:30:00+00:00"])
def test_a_notice_of_one_day_takes_no_disruption_of_another_day(start: str) -> None:
    live = dict(_FRIDAY_LIVE, starts_at=_at(start))
    assert _may_merge(0.57, _SATURDAY, live) is (start == "2026-11-27T23:30:00+00:00")
    assert _may_merge(0.57, live, _SATURDAY) is (start == "2026-11-27T23:30:00+00:00")


def test_friday_demonstration_stays_beside_the_notices_of_saturday_and_sunday() -> None:
    # Friday 27.11.2026 17:30 Vienna time (preview to Monday): before, the
    # notice of Saturday stood on place 10 with Saturday's detours and
    # "[Seit heute]", the live disruption of Friday nowhere.
    now = _at("2026-11-27T17:30:54+01:00")
    items = _assemble_feed_items(cast(list[FeedItem], [dict(_SATURDAY), dict(_SUNDAY), dict(_FRIDAY_LIVE)]), {}, now)
    assert sorted((it["title"], it["category"]) for it in items) == [
        ("1/2/71/D/1A/2A/3A: Demonstration", "Hinweis"),
        ("1/2/71/D: Demonstration", "Hinweis"),
        ("1/2/71/D: Demonstration", "Störung"),
    ]
    live = next(it for it in items if it["category"] == "Störung")
    assert live["starts_at"] == _at("2026-11-27T17:23:00+01:00") and "Stefan-Fadinger-Platz" in live["description"]
    saturday = next(it for it in items if it["title"].startswith("1/2/71/D/1A"))
    assert saturday["starts_at"] == _at("2026-11-28T00:00:00+01:00")


def test_feed_chain_shows_both_demonstrations_of_october() -> None:
    # Friday 09.10.2026 14:31 Vienna time (preview to Monday): before,
    # "1/1A/2/2A/3A/4A/57A/71/D: Demonstration am 09.10.2026, 10.10.2026 [Bis
    # Sa 10.10.]" (and "[Ab Fr 09.10. bis Sa 10.10.]" from 08.10. 15:31, before
    # announcements kept apart from what runs, 2026-11-07).
    friday = _wl(
        "1/1A/2/3A/57A/71/D: Demonstration am 09.10.2026",
        "<h2>Demonstration</h2><p>Wegen einer Demonstration kommt es zu Verkehrsmaßnahmen.</p>",
        "2026-10-09T00:00:00+02:00", "2026-10-09T17:00:00+02:00",
    )
    saturday = _wl(
        "1A/2/2A/3A/4A/71/D: Demonstration am 10.10.2026",
        "<h2>Demonstration</h2><p>Wegen einer Demonstration kommt es zu einer Einschränkung des öffentlichen Verkehrs.</p>",
        "2026-10-10T00:00:00+02:00", "2026-10-10T16:30:00+02:00",
    )
    now = _at("2026-10-09T14:31:00+02:00")
    items = _assemble_feed_items(cast(list[FeedItem], [friday, saturday]), {}, now)
    assert sorted(it["title"] for it in items) == [
        "1/1A/2/3A/57A/71/D: Demonstration am 09.10.2026",
        "1A/2/2A/3A/4A/71/D: Demonstration am 10.10.2026",
    ]

"""WL notices of one title with separate periods stay separate items (2026-12-08).

WL listed "18: Laufveranstaltung" twice: a run on Sunday 06.12.2026 from
about 09:00 to 12:00 and one on Sunday 13.12. from about 09:00 to 13:00.
The bundling of ``wl_fetch.fetch_events`` joined them into one notice from
06.12. 00:00 to 13.12. 13:00, and the feed read "[Ab So 06.12. bis 13.12.]",
a week of short service for two Sunday mornings (issue #2255,
``src/providers/wl_phases.py``). Phases of works that touch stay one item
(``tests/test_wl_bucket_start.py``).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from types import TracebackType
from typing import Any, Literal
from zoneinfo import ZoneInfo

import pytest

VIENNA = ZoneInfo("Europe/Vienna")
_MONTHS = (
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
)
_WEEKDAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")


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


def _run(day: datetime, published: datetime, until: int) -> dict[str, Any]:
    """WL's notice of a run on *day* from about 09:00 to *until* o'clock (shape of N20261123-0003)."""
    period = f"{_WEEKDAYS[day.weekday()]}, {day.day:02d}. {_MONTHS[day.month - 1]}, von etwa 09:00 Uhr bis {until}:00 Uhr."
    return {
        "title": "18: Laufveranstaltung",
        "description": (
            "<h2>Laufveranstaltung</h2><p>Wegen einer Laufveranstaltung im Bereich der Hauptallee kommt es "
            "zu folgenden Verkehrsmaßnahmen.</p><p><strong><u>Zeitraum:</u></strong><br>"
            f"{period}</p><p><strong><u>Maßnahmen:</u></strong></p><p><u>Linie 18</u><br>Betrieb nur "
            "zwischen Burggasse, Stadthalle U und Schlachthausgasse U.</p><p><strong><u>Ersatz:</u>"
            "</strong><br>Linien U2 und U3.</p>"
        ),
        "time": {
            "start": published.isoformat(),
            "end": day.replace(hour=until).isoformat(),
        },
        "relatedLines": ["18"],
        "attributes": {},
    }


def _two_runs() -> list[dict[str, Any]]:
    return [_run(_day(2), _day(-10), 12), _run(_day(9), _day(-3), 13)]


def test_two_runs_a_week_apart_stay_two_notices(monkeypatch: pytest.MonkeyPatch) -> None:
    events = sorted(_fetch(monkeypatch, _two_runs()), key=lambda e: e["starts_at"])
    assert [(e["starts_at"], e["ends_at"]) for e in events] == [
        (_day(2), _day(2).replace(hour=12)),
        (_day(9), _day(9).replace(hour=13)),
    ]
    assert len({e["guid"] for e in events}) == 2


def test_the_earlier_run_keeps_the_guid_in_either_order(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.providers.wl_topic_key import _topic_key_from_title
    from src.utils.ids import make_guid

    bundle = make_guid("wl", "Hinweis", _topic_key_from_title("18: Laufveranstaltung"), "18")
    for news in (_two_runs(), list(reversed(_two_runs()))):
        by_guid = {e["guid"]: e for e in _fetch(monkeypatch, news)}
        assert by_guid[bundle]["starts_at"] == _day(2)


def test_alone_the_later_run_takes_the_bundle_guid(monkeypatch: pytest.MonkeyPatch) -> None:
    (both_first, both_second) = sorted(_fetch(monkeypatch, _two_runs()), key=lambda e: e["starts_at"])
    (later,) = _fetch(monkeypatch, _two_runs()[1:])
    assert later["guid"] == both_first["guid"] != both_second["guid"]
    assert later["starts_at"] == _day(9)


def test_runs_on_consecutive_days_stay_two_notices(monkeypatch: pytest.MonkeyPatch) -> None:
    # Two notices of one day each touch only on the same day (2026-12-30,
    # ``tests/test_wl_notices_on_separate_days.py``).
    events = sorted(
        _fetch(monkeypatch, [_run(_day(2), _day(-10), 12), _run(_day(3), _day(-3), 13)]), key=lambda e: e["starts_at"]
    )
    assert [(e["starts_at"], e["ends_at"]) for e in events] == [
        (_day(2), _day(2).replace(hour=12)),
        (_day(3), _day(3).replace(hour=13)),
    ]


def test_works_phases_a_day_apart_still_join(monkeypatch: pytest.MonkeyPatch) -> None:
    def works(title: str, start: datetime, end: datetime) -> dict[str, Any]:
        return {
            "title": title,
            "description": "Wegen Gleisbauarbeiten Umleitung der Linie 11.",
            "time": {"start": start.isoformat(), "end": end.isoformat()},
            "relatedLines": ["11"],
            "attributes": {},
        }

    news = [works("Gleisbauarbeiten", _day(-30), _day(14)), works("Gleisbauarbeiten", _day(-5), _day(15).replace(hour=13))]
    (event,) = _fetch(monkeypatch, news)
    assert (event["starts_at"], event["ends_at"]) == (_day(-30), _day(15).replace(hour=13))


def test_works_with_days_between_their_phases_are_two_items(monkeypatch: pytest.MonkeyPatch) -> None:
    def works(title: str, start: datetime, end: datetime) -> dict[str, Any]:
        return {
            "title": title,
            "description": "Wegen Gleisbauarbeiten Umleitung der Linie 11.",
            "time": {"start": start.isoformat(), "end": end.isoformat()},
            "relatedLines": ["11"],
            "attributes": {},
        }

    later = _day(20)
    news = [
        works("Gleisbauarbeiten", _day(-30), _day(14)),
        works(f"Gleisbauarbeiten ab {later:%d.%m.%Y}", _day(-5), _day(90)),
    ]
    events = sorted(_fetch(monkeypatch, news), key=lambda e: e["starts_at"])
    assert [(e["starts_at"], e["ends_at"]) for e in events] == [(_day(-30), _day(14)), (later, _day(90))]

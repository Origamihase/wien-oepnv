"""A WL period that names several days (operator decision 2026-12-22, "Jeder genannte Tag für sich").

WL writes the month once for several days of one month: "Zeitpunkt: Am 24.
und 31. Dezember 2026" (changed operating hours of 14 bus lines,
N20261202-0003) and "Dauer: Am 02. und 03. Dezember 2026" (Rufbus 41A,
N20261201-0005). The start was the first day written with its month, the
last one: the 41A stop read "[Ab Do 03.12. bis Fr 04.12.]" on 02.12.2026,
the first day of its closure, and the bus lines would have stood as
"[Am 31.12.]" behind what runs on 24.12.

Now the first named day is the start, a range applies throughout, and a
notice of separate days shows the day that holds today or comes next
(``src/providers/wl_named_days.py``). Pinned here: the reading of the
period, the runs, the period a notice shows at a given moment, the WL
fetch with the two real records, and the time line the feed reads.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import UTC, date, datetime, timedelta, tzinfo
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

import src.build_feed as bf
from src.providers import wl_fetch
from src.providers.wl_named_days import NamedDays, shown_period
from src.providers.wl_period import extract_start_from_description, named_days_from_description
from src.utils import raw_capture
from tests._conftest.build_feed_bindings import setattr_all

VIENNA = ZoneInfo("Europe/Vienna")
NBSP = "\u00a0"
# WL published the notice of 24. and 31. December on 15.12.2026 06:00.
PUBLISHED = datetime(2026, 12, 15, 6, 0, tzinfo=VIENNA)


def _at(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=VIENNA)


def _period(text: str) -> str:
    return f"<p><strong><u>Zeitraum:</u></strong> {text}</p>"


# The real description of N20261202-0003 up to its first table rows.
CHRISTMAS = (
    "<h2>Geänderte Betriebszeiten</h2><p>An Heiligabend und Silvester gelten für folgende Linien "
    "wegen geringer Nachfrage geänderte Betriebszeiten.</p><p><strong><u>Zeitpunkt:</u></strong>"
    "<br>Am 24. und 31. Dezember 2026.</p><p><strong><u>Änderungen:</u></strong></p><table "
    'style="min-width: 100px;"><tbody><tr><th colspan="1" rowspan="1"><br>Linie<br>Line</th>'
    '<th colspan="1" rowspan="1"><br>Änderung<br>Change       </th><th colspan="1" rowspan="1">'
    '<br> 24. Dezember<br>December 24</th><th colspan="1" rowspan="1"><br>31. Dezember<br>December 31'
    '</th></tr><tr><td colspan="1" rowspan="1">1A</td><td colspan="1" rowspan="1"><strong>Kein '
    'Betrieb</strong><br>No service</td><td colspan="1" rowspan="1"><strong>Ab ca. 14:00 Uhr'
    '</strong><br>From approx. 2:00 PM</td><td colspan="1" rowspan="1"><strong>Ganztägig</strong>'
    '<br>Whole day</td></tr><tr><td colspan="1" rowspan="1">7B</td><td colspan="1" rowspan="1">'
    '<strong>Kein Betrieb</strong><br>No service</td><td colspan="1" rowspan="1"><strong>Ganztägig'
    '</strong><br>Whole day</td><td colspan="1" rowspan="1"><strong>Ganztägig</strong><br>Whole day'
    "</td></tr></tbody></table><p></p>"
)
# The real description of N20261201-0005.
RUFBUS_41A = (
    "<p><strong><u>Haltestellenauflassung der Rufbuslinie 41A in beiden Richtungen</u></strong></p>"
    "<p><strong><u>Haltestelle:</u></strong> Khevenhüllerstraße</p><p><strong><u>Dauer:</u></strong> "
    "Am 02. und 03. Dezember 2026</p><p><strong><u>Grund:</u></strong> Umleitung über Starkfriedgasse "
    "wegen Bauarbeiten</p>"
)


# --- The start ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        pytest.param(CHRISTMAS, _at(2026, 12, 24), id="N20261202-0003"),
        pytest.param(RUFBUS_41A, _at(2026, 12, 2), id="N20261201-0005"),
        (_period("Am 24. und am 31. Dezember 2026"), _at(2026, 12, 24)),
        (_period("Am 5., 6. und 7. Jänner 2027"), _at(2027, 1, 5)),
        (_period("Am 24./25. Dezember"), _at(2026, 12, 24)),
        (_period("24.12. und 31.12.2026"), _at(2026, 12, 24)),
        (_period("Am 24. Dezember sowie am 31. Dezember 2026"), _at(2026, 12, 24)),
        (_period("Vom 24. bis 26. Dezember 2026"), _at(2026, 12, 24)),
        (_period("Von Montag, 28. bis Mittwoch, 30. Dezember 2026"), _at(2026, 12, 28)),
        (_period("24.–26.12.2026"), _at(2026, 12, 24)),
        # Over the turn of the year, the year written at either end.
        (_period("Am 30. Dezember und 2. Jänner 2027"), _at(2026, 12, 30)),
        (_period("Am 28. Dezember 2026 und 4. Jänner"), _at(2026, 12, 28)),
        (_period("Am 30., 31. Dezember und 1. Jänner"), _at(2026, 12, 30)),
    ],
)
def test_the_first_named_day_is_the_start(description: str, expected: datetime) -> None:
    assert extract_start_from_description(description, reference_date=PUBLISHED) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Days written each with its month began with the first before (11A, 85A).
        ("Samstag, 21. März 2026 und Sonntag, 22. März 2026.", _at(2026, 3, 21)),
        (
            "Mittwoch, 05. August 2026 und Donnerstag, 06. August 2026, jeweils von etwa 20:00 Uhr "
            "bis etwa 01:00 Uhr des Folgetages.",
            _at(2026, 8, 5),
        ),
        ("Ab Montag, 05. Oktober 2026, etwa 06:30 Uhr auf Dauer von etwa sechs Wochen", _at(2026, 10, 5)),
        # A night named behind the start is no list.
        (
            "Ab Dienstag, 07. Juli 2026, Betriebsbeginn (Nacht von 06. auf 07.), bis voraussichtlich "
            "Samstag, 05. September 2026",
            _at(2026, 7, 7),
        ),
        # A clock time with a dot and a number that is no day.
        ("Ab 24. Dezember 2026, 14.00 Uhr bis 26. Dezember", _at(2026, 12, 24)),
        ("Am 24. Dezember 2026, 6. Bezirk", _at(2026, 12, 24)),
        ("2. Phase ab 07. September 2026", _at(2026, 9, 7)),
        # Days that do not rise are no list: the first dated day, as before.
        ("Am 31. und 24. Dezember 2026", _at(2026, 12, 24)),
    ],
)
def test_other_periods_keep_their_start(text: str, expected: datetime) -> None:
    assert extract_start_from_description(_period(text), reference_date=PUBLISHED) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Am 24. und 31. Dezember 9999",
        "Am 24. und 31. Dezember 0000",
        "Am 30. und 31. Dezember 1999",
        "Vom 1. bis 2. Jänner 2101",
        # A month 0 and a day the month does not have.
        "Am 24.00. und 31.12.2026",
        "Am 30. und 31. Februar 2026",
        "Ab 1. 24. Dezember 2026",
    ],
)
def test_a_list_with_a_day_that_cannot_be_read_gives_no_start(text: str) -> None:
    assert extract_start_from_description(_period(text), reference_date=PUBLISHED) is None
    assert named_days_from_description(_period(text), reference_date=PUBLISHED) is None


# --- The runs -------------------------------------------------------------------


def _runs(description: str) -> list[tuple[date, date]]:
    named = named_days_from_description(description, reference_date=PUBLISHED)
    assert named is not None
    return list(named.runs)


def _day(month: int, day: int, year: int = 2026) -> date:
    return date(year, month, day)


@pytest.mark.parametrize(
    ("description", "runs"),
    [
        pytest.param(CHRISTMAS, [(_day(12, 24), _day(12, 24)), (_day(12, 31), _day(12, 31))], id="N20261202-0003"),
        pytest.param(RUFBUS_41A, [(_day(12, 2), _day(12, 3))], id="N20261201-0005"),
        (_period("Am 5., 6. und 7. Jänner 2027"), [(_day(1, 5, 2027), _day(1, 7, 2027))]),
        (_period("Vom 24. bis 26. Dezember 2026"), [(_day(12, 24), _day(12, 26))]),
        (
            _period("Vom 24. bis 26. Dezember 2026 und am 31. Dezember 2026"),
            [(_day(12, 24), _day(12, 26)), (_day(12, 31), _day(12, 31))],
        ),
        (_period("Am 30., 31. Dezember und 1. Jänner"), [(_day(12, 30), _day(1, 1, 2027))]),
        (_period("Ab Montag, 05. Oktober 2026"), [(_day(10, 5), _day(10, 5))]),
    ],
)
def test_the_named_days_fall_into_runs(description: str, runs: list[tuple[date, date]]) -> None:
    assert _runs(description) == runs


# --- The period a notice shows ------------------------------------------------------

TWO_DAYS = NamedDays(_day(12, 24), ((_day(12, 24), _day(12, 24)), (_day(12, 31), _day(12, 31))))
WL_END = _at(2026, 12, 31, 23, 59)


@pytest.mark.parametrize(
    ("now", "shown"),
    [
        (_at(2026, 12, 22, 14), (_at(2026, 12, 24), _at(2026, 12, 24, 23, 59))),
        (_at(2026, 12, 24, 10), (_at(2026, 12, 24), _at(2026, 12, 24, 23, 59))),
        (_at(2026, 12, 24, 23, 58), (_at(2026, 12, 24), _at(2026, 12, 24, 23, 59))),
        # From Christmas Day it is announced for New Year's Eve.
        (_at(2026, 12, 25, 0, 1), (_at(2026, 12, 31), WL_END)),
        (_at(2026, 12, 28, 9), (_at(2026, 12, 31), WL_END)),
        (_at(2026, 12, 31, 12), (_at(2026, 12, 31), WL_END)),
        # After the last day: the last run, with WL's end.
        (_at(2027, 1, 1, 0, 30), (_at(2026, 12, 31), WL_END)),
    ],
)
def test_a_notice_of_separate_days_shows_the_day_of_today_or_the_next(
    now: datetime, shown: tuple[datetime, datetime]
) -> None:
    assert shown_period(TWO_DAYS, _at(2026, 12, 24), WL_END, now.astimezone(UTC)) == shown


def test_the_start_never_moves_before_the_settled_one() -> None:
    # Published on the first day itself: the publication stays the start.
    published = _at(2026, 12, 24, 6)
    assert shown_period(TWO_DAYS, published, WL_END, _at(2026, 12, 24, 10)) == (published, _at(2026, 12, 24, 23, 59))
    assert shown_period(TWO_DAYS, published, WL_END, _at(2026, 12, 27, 10)) == (_at(2026, 12, 31), WL_END)


def test_an_earlier_end_of_wl_stays() -> None:
    end = _at(2026, 12, 24, 17)
    assert shown_period(TWO_DAYS, _at(2026, 12, 24), end, _at(2026, 12, 24, 10)) == (_at(2026, 12, 24), end)


def test_a_run_that_wl_does_not_reach_leaves_the_period_as_it_was() -> None:
    end = _at(2026, 12, 26, 12)
    assert shown_period(TWO_DAYS, _at(2026, 12, 24), end, _at(2026, 12, 25, 10)) == (_at(2026, 12, 24), end)


def test_a_notice_without_an_end_ends_with_its_day_until_the_last() -> None:
    assert shown_period(TWO_DAYS, _at(2026, 12, 24), None, _at(2026, 12, 23, 10)) == (
        _at(2026, 12, 24),
        _at(2026, 12, 24, 23, 59),
    )
    assert shown_period(TWO_DAYS, _at(2026, 12, 24), None, _at(2026, 12, 26, 10)) == (_at(2026, 12, 31), None)


@pytest.mark.parametrize(
    "start",
    [
        # A title date or a restated year elsewhere keeps its own period.
        _at(2027, 1, 10),
        _at(2026, 12, 15, 6),
        None,
    ],
)
def test_a_start_outside_the_named_days_keeps_the_period(start: datetime | None) -> None:
    assert shown_period(TWO_DAYS, start, WL_END, _at(2026, 12, 22, 14)) == (start, WL_END)


def test_one_run_or_no_days_keep_the_period() -> None:
    one_run = NamedDays(_day(12, 2), ((_day(12, 2), _day(12, 3)),))
    start, end = _at(2026, 12, 2), _at(2026, 12, 4, 1)
    assert shown_period(one_run, start, end, _at(2026, 12, 1, 18)) == (start, end)
    assert shown_period(None, start, end, _at(2026, 12, 1, 18)) == (start, end)


# --- The WL fetch ---------------------------------------------------------------


class _AnyDatetime(type):
    """Every ``datetime`` is an instance: the modules that get the frozen class still check types."""

    def __instancecheck__(cls, instance: object) -> bool:
        return isinstance(instance, datetime)


def _frozen(now: datetime) -> type[datetime]:
    """``datetime`` whose ``now`` is *now*."""

    class _FrozenDatetime(datetime, metaclass=_AnyDatetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:  # type: ignore[override]
            return now if tz is None else now.astimezone(tz)

    return _FrozenDatetime


def _poi(name: str, title: str, description: str, lines: list[str], time: dict[str, str]) -> dict[str, Any]:
    """One record in the shape of WL's newsList (data/raw/wl/newsList.json)."""
    return {
        "alertCause": "undefined alert cause",
        "alertCauseId": 255,
        "description": description,
        "id": name,
        "location": {"properties": {"attributes": {}, "coordName": "WGS84", "type": "news"}, "type": "Feature"},
        "name": name,
        "refPoiCategoryId": 13296,
        "relatedLines": lines,
        "time": time,
        "title": title,
    }


CHRISTMAS_POI = _poi(
    "N20261202-0003",
    "7B, 61B, 64B, 71B, 79B, 95B, 1A, 2A, 3A, 27A, 73A, 87A, 88A, 96A: Netzänderung",
    CHRISTMAS,
    ["1A", "2A", "3A", "27A", "73A", "87A", "88A", "96A", "7B", "61B", "64B", "71B", "79B", "95B"],
    {
        "end": "2026-12-31T23:59:00.000+0100",
        "start": "2026-12-15T06:00:00.000+0100",
        "validFrom": "2026-12-24T06:00:00.000+0100",
    },
)
RUFBUS_POI = _poi(
    "N20261201-0005",
    "Rufbus 41A: Haltestellenverlegung",
    RUFBUS_41A,
    ["41AR"],
    {
        "end": "2026-12-04T01:00:00.000+0100",
        "start": "2026-12-01T15:01:00.000+0100",
        "validFrom": "2026-12-01T15:01:00.000+0100",
    },
)


def _fetch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, now: datetime, poi: dict[str, Any]) -> dict[str, Any]:
    """The one item ``fetch_events`` makes of *poi* at *now*."""
    monkeypatch.setattr(wl_fetch, "datetime", _frozen(now.astimezone(UTC)))
    monkeypatch.setattr(raw_capture, "RAW_ROOT", tmp_path / "raw")
    responses = {
        "trafficInfoList": {"data": {"trafficInfos": []}, "message": {"value": "OK"}},
        "newsList": {"data": {"pois": [poi]}, "message": {"value": "OK"}},
    }
    monkeypatch.setattr(wl_fetch, "_get_json", lambda path, **kwargs: responses[path])
    items = wl_fetch.fetch_events()
    assert len(items) == 1
    return items[0]


@pytest.mark.parametrize(
    ("now", "starts_at", "ends_at"),
    [
        (_at(2026, 12, 22, 14), _at(2026, 12, 24), _at(2026, 12, 24, 23, 59)),
        (_at(2026, 12, 24, 10), _at(2026, 12, 24), _at(2026, 12, 24, 23, 59)),
        (_at(2026, 12, 25, 0, 1), _at(2026, 12, 31), _at(2026, 12, 31, 23, 59)),
        (_at(2026, 12, 31, 10), _at(2026, 12, 31), _at(2026, 12, 31, 23, 59)),
    ],
)
def test_fetch_gives_the_christmas_notice_the_day_of_today_or_the_next(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, now: datetime, starts_at: datetime, ends_at: datetime
) -> None:
    item = _fetch(monkeypatch, tmp_path, now, CHRISTMAS_POI)
    assert item["category"] == "Hinweis"
    assert (item["starts_at"], item["ends_at"]) == (starts_at, ends_at)
    # The identity keeps the first named day, whichever day shows.
    assert "|D=2026-12-24|" in item["_identity"]


@pytest.mark.parametrize("now", [_at(2026, 12, 1, 18, 5), _at(2026, 12, 2, 11), _at(2026, 12, 3, 11)])
def test_fetch_gives_the_41a_closure_its_first_day(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, now: datetime
) -> None:
    item = _fetch(monkeypatch, tmp_path, now, RUFBUS_POI)
    # Two days in a row are one run: WL's end of the second night stays.
    assert (item["starts_at"], item["ends_at"]) == (_at(2026, 12, 2), _at(2026, 12, 4, 1))


# --- What the feed reads --------------------------------------------------------


@pytest.mark.parametrize(
    ("now", "line"),
    [
        (_at(2026, 12, 22, 14), "Am Do 24.12."),
        (_at(2026, 12, 24, 10), "Heute"),
        (_at(2026, 12, 27, 10), "Am Do 31.12."),
        (_at(2026, 12, 31, 10), "Heute"),
    ],
)
def test_the_feed_reads_the_day_of_today_or_the_next(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, now: datetime, line: str
) -> None:
    item = _fetch(monkeypatch, tmp_path, now, CHRISTMAS_POI)
    assert bf.format_local_times(item["starts_at"], item["ends_at"], now).replace(NBSP, " ") == line

    # The rendering reads the clock itself (``time_line.datetime.now``).
    setattr_all(monkeypatch, bf, "datetime", _frozen(now))
    state: dict[str, Any] = {}
    ordered = bf._assemble_feed_items(bf._normalize_item_datetimes([item]), state, now)
    rss = bf._make_rss(ordered, now, state)
    descriptions = [str(node.text) for node in ET.fromstring(rss).findall("./channel/item/description")]
    assert len(descriptions) == 1
    assert descriptions[0].replace(NBSP, " ").rstrip().endswith(f"[{line}]")


def test_the_41a_closure_reads_its_first_day_the_evening_before(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    now = _at(2026, 12, 1, 18, 5)
    item = _fetch(monkeypatch, tmp_path, now, RUFBUS_POI)
    assert bf.format_local_times(item["starts_at"], item["ends_at"], now).replace(NBSP, " ") == "Ab Mi 02.12. bis Fr 04.12."
    assert bf.format_local_times(item["starts_at"], item["ends_at"], now + timedelta(hours=16)).replace(
        NBSP, " "
    ) == "Bis Fr 04.12."

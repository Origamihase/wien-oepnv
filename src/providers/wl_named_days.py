"""The days a Wiener Linien period names, and which of them a notice shows now.

WL writes the month once for several days of one month: "Zeitpunkt: Am
24. und 31. Dezember 2026" (changed operating hours of 14 bus lines on
Christmas Eve and New Year's Eve, N20261202-0003, published 15.12.2026),
"Dauer: Am 02. und 03. Dezember 2026" (Rufbus 41A, stop Khevenhüllerstraße
closed, N20261201-0005). The start was the first day written with its
month, so such a period began with its last day: on Wednesday 02.12.2026,
the first day of the closure, the feed read "[Ab Do 03.12. bis Fr 04.12.]"
for the 41A stop, and the bus lines would have stood as "[Am 31.12.]"
behind what runs on 24.12. A range written the same way ("vom 24. bis 26.
Dezember") began on its last day too.

Operator decision 2026-12-22 (Michael, decision card "Jeder genannte Tag
für sich"): a notice that names several days applies on each of them. Its
first named day is its start; a range ("vom 24. bis 26.") applies
throughout. When the days fall into separate runs ("24. und 31."), the
notice shows the run that holds today or comes next
(:func:`shown_period`): on 24.12. it is today's, from 25.12. to 30.12. it
is announced for 31.12., on 31.12. it is today's again. Consecutive days
("02. und 03.") are one run, like a range.

In the WL texts since 15.02.2026 (8,831 texts of the raw answers and the
cache) four periods name several days: the two above, and "Samstag, 21.
März 2026 und Sonntag, 22. März 2026" (11A) and "Mittwoch, 05. August 2026
und Donnerstag, 06. August 2026" (85A), which already began with their
first day. No disruption text carries a period (0 of 3,434 since
13.10.2026), so only notices read their runs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from ..utils.vienna_clock import VIENNA_TZ as _VIENNA_TZ, plausible_moment
from .wl_title_dates import _MONTHS_DE, _expand_two_digit_year, _resolve_missing_year

_WEEKDAYS = "Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag"
_MONTHS_ALT = "|".join(re.escape(m) for m in _MONTHS_DE)

# The first day written with its month, as the start has always been read
# ("Ab Montag, 05. Oktober 2026", "Von 08. September 2026 bis …", "Ab 07.09.").
FIRST_DATED_DAY_RE = re.compile(
    r"\b(\d{1,2})\.\s*(?:(\d{1,2})\.(\d{4}|\d{2})?|(" + _MONTHS_ALT + r")\b(?:\s+(\d{4}))?)",
    re.IGNORECASE | re.UNICODE,
)
# One day of a list or range: "31. Dezember 2026", "31.12.2026", "24.12.",
# "Samstag, 21. März 2026", or a day without its month ("24." of "24. und
# 31. Dezember"). A number with more digits behind it ("14.00 Uhr") is a
# time, not a day.
_DAY_RE = re.compile(
    r"(?:\b(?:" + _WEEKDAYS + r"),?\s+)?"
    r"\b(?P<day>\d{1,2})\.(?:\s*(?P<month_num>\d{1,2})\.(?P<year_num>\d{4}|\d{2})?"
    r"|\s*(?P<month_word>" + _MONTHS_ALT + r")\b(?:\s+(?P<year_word>\d{4}))?"
    r"|(?!\s*\d))",
    re.IGNORECASE | re.UNICODE,
)
# Between two days of a list: "24. und 31.", "5., 6. und 7.", "24./25.",
# "24. Dezember sowie am 31. Dezember".
_LIST_SEP_RE = re.compile(r"\s*(?:,|/|&|\bund\b|\bsowie\b)\s*(?:(?:am|den)\s+)?", re.IGNORECASE)
# Between the first and the last day of a range: "vom 24. bis 26.", "Von
# Montag, 28. bis Mittwoch, 30. Dezember 2026", "24.–26.12.".
_RANGE_SEP_RE = re.compile(
    r"\s*(?:\bbis\b|–|-)\s*(?:(?:einschließlich|inklusive|zum|voraussichtlich|etwa|ca\.|circa)\s+)*",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class NamedDays:
    """The days a period names: its first day, and its runs of consecutive days in order."""

    first: date
    runs: tuple[tuple[date, date], ...]


def _day(year: int, month: int, day: int) -> datetime | None:
    """Midnight Europe/Vienna of the day, ``None`` for no such day or a year outside ``PLAUSIBLE_YEARS``."""
    try:
        return plausible_moment(datetime(year, month, day, tzinfo=_VIENNA_TZ))
    except ValueError:
        return None


def _joined(text: str, first: re.Match[str]) -> list[tuple[re.Match[str], bool]]:
    """*first* and the days joined to it, each with whether a range ("bis") leads to it."""
    days = [(first, False)]
    pos = first.end()
    while True:
        for separator, is_range in ((_LIST_SEP_RE, False), (_RANGE_SEP_RE, True)):
            sep = separator.match(text, pos)
            day = _DAY_RE.match(text, sep.end()) if sep else None
            if day is not None:
                days.append((day, is_range))
                pos = day.end()
                break
        else:
            return days


def _years(
    months: list[int], days: list[int], years: list[int | None], reference: datetime
) -> list[int] | None:
    """Every year: a missing one follows the neighbour written with one, else the first day's nearest to *reference*.

    The year changes only where the month goes back ("28. Dezember 2026 und
    4. Jänner", "30. Dezember und 2. Jänner 2027"); days of one month share
    their year, so days that fall within it do not rise.
    """
    written = next((i for i, year in enumerate(years) if year is not None), None)
    if written is None:
        first = _resolve_missing_year(months[0], days[0], reference)
        if first is None:
            return None
        years[0], written = first, 0
    filled: list[int] = [0] * len(years)
    for i in range(written, len(years)):
        year = years[i]
        later = i > written and months[i] < months[i - 1]
        filled[i] = year if year is not None else filled[i - 1] + int(later)
    for i in range(written - 1, -1, -1):
        year = years[i]
        earlier = months[i] > months[i + 1]
        filled[i] = year if year is not None else filled[i + 1] - int(earlier)
    return filled


def _named(joined: list[tuple[re.Match[str], bool]], reference: datetime) -> NamedDays | None:
    """The days of *joined*, ``None`` unless every day reads and they rise.

    A day without its month takes the month of the next day that has one;
    days without a month at the end are not part of it.
    """
    groups = [match.groupdict() for match, _ in joined]
    months: list[int | None] = [
        int(g["month_num"]) if g["month_num"] else _MONTHS_DE[g["month_word"].lower()] if g["month_word"] else None
        for g in groups
    ]
    while months and months[-1] is None:
        months.pop()
    if not months:
        return None
    for i in range(len(months) - 2, -1, -1):
        if months[i] is None:
            months[i] = months[i + 1]
    count = len(months)
    days = [int(g["day"]) for g in groups[:count]]
    written: list[int | None] = [
        _expand_two_digit_year(g["year_num"]) if g["month_num"] else int(g["year_word"]) if g["year_word"] else None
        for g in groups[:count]
    ]
    resolved_months = [month if month is not None else 0 for month in months]
    years = _years(resolved_months, days, written, reference)
    if years is None:
        return None
    moments = [_day(year, month, day) for year, month, day in zip(years, resolved_months, days, strict=True)]
    dates = [moment.date() for moment in moments if moment is not None]
    if len(dates) != count:
        return None
    runs: list[tuple[date, date]] = [(dates[0], dates[0])]
    for when, (_, is_range) in zip(dates[1:], joined[1:count], strict=True):
        begin, until = runs[-1]
        if when < until or (when == until and not is_range):
            return None
        if is_range or when == until + timedelta(days=1):
            runs[-1] = (begin, when)
        else:
            runs.append((when, when))
    return NamedDays(dates[0], tuple(runs))


def read_named_days(text: str, reference: datetime) -> NamedDays | None:
    """The days the start of a period *text* names, ``None`` without a day written with its month.

    The first day written with its month (:data:`FIRST_DATED_DAY_RE`) is
    the day the period has always begun with. Days without their month
    joined to it in front ("24. und", "vom 24. bis", "5., 6. und") come
    first now, and the days joined behind it belong to the period too. A
    missing year resolves like the start's always has (the occurrence
    nearest *reference*), or follows the day next to it that names one.
    Days that do not rise, a day that does not exist and a year outside
    ``PLAUSIBLE_YEARS`` leave that first dated day alone, as before.
    """
    anchor = FIRST_DATED_DAY_RE.search(text)
    if anchor is None:
        return None
    for first in _DAY_RE.finditer(text):
        if first.start("day") > anchor.start():
            break
        joined = _joined(text, first)
        if any(day.start("day") == anchor.start() for day, _ in joined):
            named = _named(joined, reference)
            if named is not None:
                return named
    single = _DAY_RE.match(text, anchor.start())
    return _named([(single, False)], reference) if single else None


def _day_end(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, 23, 59, tzinfo=_VIENNA_TZ)


def shown_period(
    named: NamedDays | None, start: datetime | None, end: datetime | None, now: datetime
) -> tuple[datetime | None, datetime | None]:
    """``(starts_at, ends_at)`` of a notice *now*: the run of its named days that holds today or comes next.

    *start* is the start the notice's sources settled on
    (``wl_plausibility.plausible_start``), *end* the end it shows. Only
    separate runs change them, and only when *start* lies within the named
    days (a title date or a stale year elsewhere keeps its own period):
    the run that ends today or later, else the last one, begins at its
    first day (never before *start*) and ends at 23:59 of its last day; the
    last run keeps *end*, WL's end of the notice. A run that WL's end does
    not reach leaves the period as it was.
    """
    if named is None or len(named.runs) < 2 or start is None:
        return start, end
    first, last = named.runs[0][0], named.runs[-1][1]
    if not first <= start.astimezone(_VIENNA_TZ).date() <= last:
        return start, end
    today = now.astimezone(_VIENNA_TZ).date()
    index = next((i for i, (_, until) in enumerate(named.runs) if until >= today), len(named.runs) - 1)
    begin, until = named.runs[index]
    shown_start = max(start, datetime(begin.year, begin.month, begin.day, tzinfo=_VIENNA_TZ))
    shown_end = end if index == len(named.runs) - 1 else min(end or _day_end(until), _day_end(until))
    if shown_end is not None and shown_end < shown_start:
        return start, end
    return shown_start, shown_end


__all__ = ["FIRST_DATED_DAY_RE", "NamedDays", "read_named_days", "shown_period"]

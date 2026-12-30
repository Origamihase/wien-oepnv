"""Notices of one title with separate periods stay separate items (2026-12-08).

The bundling of ``wl_fetch.fetch_events`` (C) joins WL messages of one
category, one topic and one line set into one item, and a notice spans
the periods of its members (``tests/test_wl_bucket_start.py``). That holds
for phases of works that follow each other; it does not hold for one
measure that WL announces twice for two days. On
06.12.2026 WL listed "18: Laufveranstaltung" twice, a run on Sunday 06.12.
from about 09:00 to 12:00 and one on Sunday 13.12. from about 09:00 to
13:00 (N20261123-0003, N20261130-0002). The bundle became one notice from
06.12. 00:00 to 13.12. 13:00, and the feed read "Linie 18: Betrieb nur
zwischen Burggasse, Stadthalle und Schlachthausgasse. … [Ab So 06.12. bis
13.12.]" (04.12. to 06.12.) and "[Bis 13.12.]" (06.12. 00:00 to 11:30
Vienna time): a week of short service for two Sunday mornings. The span of
a week also kept the notice from giving way to WL's live incident of the
run ("18: LCC - Lauf", ``_yield_notices_to_incidents`` takes only a notice
of one operating day), and both stood in the feed (finding of the KI
watcher, issue #2255).

So a notice joins a bundle only while their periods touch, give or take a
day (``_PHASE_SLACK``, as ``wl_notices._WORKS_SPAN_SLACK``); works "ab
20.10." after works until 15.10. are two items as well, and the days
between them no longer read as works. A notice
whose period lies apart is its own item, the same rule the fuzzy merge
keeps for an announcement and what runs (``feed.merge_items._may_merge``,
2026-11-07). A notice with no start or no end touches every period, as
before. Disruptions keep their bundles: WL reuses old display tickers for
a new incident.

Of several separate items of one bundle key the earliest keeps the key as
its GUID; a later one gets the key with its start date. When the earlier
one leaves the source, the later one takes the key.

Two notices of one day each touch only on the same day (2026-12-30). The
day of slack is for phases of works, which run for days; it also joined
two events on consecutive days into one notice. On 29.12.2026 WL announced
two demonstrations on the Ring, "Demonstration am 01.01.2027" (Friday 12:45
to 15:00, Ringstraße and Rennweg, N20261229-0001) and "Demonstration am
02.01.2027" (Saturday 14:00 to 16:00, N20261229-0002). The bundle became
one notice from 01.01. 00:00 to 02.01. 16:00 with the first title and
text, and the feed would have read "1/2/71/D: Demonstration am 01.01.2027
… [Ab Fr 01.01.2027 bis Sa 02.01.2027]" on 31.12. and "[Bis Sa 02.01.]"
until 15:00 on 01.01.: one demonstration over two days, and the second one
unseen. A period lies within one day when it begins and ends on the same
Vienna date (an end at midnight belongs to the day before); a night from
22:00 to 05:00 spans two. The feed's own merge keeps such notices apart as
well (``on_separate_days`` in ``feed.merge_items._may_merge``): there the
demonstrations of 09.10. and 10.10.2026 had become "Demonstration am
09.10.2026, 10.10.2026 [Ab Fr 09.10. bis Sa 10.10.]" with the text of the
first, and those of 28.11. and 29.11. "1/2/71/D/1A/2A/3A: Demonstration …
[Ab Sa 28.11. bis So 29.11.]", Saturday's detours read as lasting until
Sunday. Operator decision 2026-12-30: one notice for each day.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Any

from ..utils.ids import make_guid
from ..utils.vienna_clock import VIENNA_TZ

__all__ = ["_phase_key", "_phase_guids", "on_separate_days", "single_day"]

_PHASE_SLACK = timedelta(days=1)
_LAST_MOMENT = timedelta(microseconds=1)


def _one_day(start: object, end: object) -> date | None:
    """The Vienna date of a period from *start* to *end* that lies within one day, else ``None``.

    An end at midnight belongs to the day before ("01.01. 00:00 to 02.01. 00:00"
    is Friday alone).
    """
    if not (isinstance(start, datetime) and isinstance(end, datetime)):
        return None
    first = start.astimezone(VIENNA_TZ).date()
    last = (end - _LAST_MOMENT).astimezone(VIENNA_TZ).date() if end > start else first
    return first if first == last else None


def single_day(item: Mapping[str, Any]) -> date | None:
    """The Vienna date of *item* when its period (``starts_at`` to ``ends_at``) lies within one day, else ``None``."""
    return _one_day(item.get("starts_at"), item.get("ends_at"))


def on_separate_days(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """Whether the periods of *a* and *b* (``starts_at`` to ``ends_at``) lie within one day each, on different days."""
    day_a = single_day(a)
    day_b = single_day(b)
    return day_a is not None and day_b is not None and day_a != day_b


def _touches(bucket: dict[str, Any], ev: dict[str, Any]) -> bool:
    """Whether the period of *ev* touches that of *bucket*, give or take ``_PHASE_SLACK``.

    Two periods of one day each touch only on the same day (see module doc).
    """
    if on_separate_days(bucket, ev):
        return False
    start_a, end_a = bucket.get("starts_at"), bucket.get("ends_at")
    start_b, end_b = ev.get("starts_at"), ev.get("ends_at")
    if not (
        isinstance(start_a, datetime) and isinstance(end_a, datetime)
        and isinstance(start_b, datetime) and isinstance(end_b, datetime)
    ):
        return True
    return start_a <= end_b + _PHASE_SLACK and start_b <= end_a + _PHASE_SLACK


def _phase_key(
    phases: dict[str, list[str]], buckets: dict[str, dict[str, Any]], ev: dict[str, Any], key: str
) -> str:
    """The bundle *ev* joins under the bundle *key*: one whose period it touches, else a new one."""
    keys = phases.setdefault(key, [key])
    if ev.get("category") != "Hinweis":
        return key
    for candidate in keys:
        bucket = buckets.get(candidate)
        if bucket is None or _touches(bucket, ev):
            return candidate
    new_key = make_guid(key, str(ev.get("starts_at")), str(len(keys)))
    keys.append(new_key)
    return new_key


def _phase_guids(phases: dict[str, list[str]], buckets: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """*buckets* keyed by GUID: the earliest of separate items keeps the bundle key (see above)."""
    out: dict[str, dict[str, Any]] = {}
    for key, bucket in buckets.items():
        out.setdefault(key, bucket)
    for key, keys in phases.items():
        if len(keys) < 2:
            continue
        members = sorted(
            (buckets[k] for k in keys if k in buckets), key=lambda b: str(b.get("starts_at") or "~")
        )
        for k in keys:
            out.pop(k, None)
        for index, bucket in enumerate(members):
            guid = key if index == 0 else make_guid(key, str(bucket.get("starts_at")))
            out[guid] = bucket
    return out

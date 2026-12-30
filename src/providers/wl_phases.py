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

Two notices of one day each on consecutive days touch as well and stay
one item, with the first title and text and a period over both days
(operator decision 2026-12-30, "Nein, so lassen": on the first day the
viewer sees at once that the next day is affected too): "Demonstration am
01.01.2027" and "Demonstration am 02.01.2027" (N20261229-0001/-0002)
read "[Ab Fr 01.01.2027 bis Sa 02.01.2027]".

Of several separate items of one bundle key the earliest keeps the key as
its GUID; a later one gets the key with its start date. When the earlier
one leaves the source, the later one takes the key.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ..utils.ids import make_guid

__all__ = ["_phase_key", "_phase_guids"]

_PHASE_SLACK = timedelta(days=1)


def _touches(bucket: dict[str, Any], ev: dict[str, Any]) -> bool:
    """Whether the period of *ev* touches that of *bucket*, give or take ``_PHASE_SLACK``."""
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

"""``quelle-einbruch``: a source has dropped below half of its own quiet hours (operator decision 2026-12-22).

Until then the rule took half of the median of seven days. On 2026-12-12 the
track works on lines 25, 26 and 27 ended and WL's list of disruptions fell for
good, from 26 entries in the quiet hours to 8; the issue opened 26 times until
the median had followed (#2261). The counts below are the real ones of those
days, one per Update run.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from scripts import feed_watch as fw

START = datetime(2026, 12, 4, 23, 0, tzinfo=UTC)  # 05.12. 00:00 in Vienna, then a run every half hour
WEEK = 7 * 48

# WL disruptions from 05.12. to 14.12.2026, two lines a day.
WL_DISRUPTIONS = [
    int(count)
    for count in """
    36 36 53 47 44 43 43 77 33 32 28 26 51 51 43 42 45 44 43 49 49 49 47 66
    73 75 68 69 73 72 67 67 106 147 113 77 64 64 100 108 66 64 67 39 43 46 38 47
    25 31 34 31 33 33 34 60 33 32 29 26 26 26 26 25 25 25 25 25 26 37 37 37
    38 26 26 47 47 25 26 29 28 32 29 28 28 27 28 28 61 60 32 28 29 41 48 33
    25 25 27 31 31 31 31 55 31 30 27 26 30 28 27 29 29 27 26 27 32 78 69 48
    72 50 30 27 26 27 43 43 43 44 40 58 53 35 34 48 48 33 30 38 38 25 25 25
    34 47 34 31 31 31 31 55 31 30 27 26 26 38 38 27 26 25 25 25 25 25 26 26
    26 25 26 27 34 34 39 52 41 32 30 30 30 30 44 44 36 36 43 48 48 39 28 26
    26 44 46 32 32 32 60 111 32 40 36 27 28 28 34 35 42 41 31 37 36 37 42 47
    47 43 49 48 47 46 56 59 74 75 71 86 72 101 123 91 63 70 60 87 91 43 40 39
    31 30 52 53 31 31 31 55 31 30 27 25 26 25 27 26 27 28 27 27 25 38 39 48
    66 54 41 37 36 32 42 41 29 34 32 29 29 28 28 28 27 29 33 36 36 27 27 27
    25 24 26 30 30 30 30 53 30 29 26 25 25 31 76 72 78 78 73 73 74 84 87 93
    85 61 83 46 36 39 191 186 37 36 45 51 62 62 56 43 36 33 32 29 40 39 29 27
    51 43 28 27 13 11 11 17 12 9 11 9 8 8 8 8 8 8 10 13 51 53 53 53
    39 44 46 31 43 52 53 59 52 78 87 97 85 68 68 30 34 29 19 19 20 16 13 8
    8 8 10 10 10 11 11 16 11 10 10 9 9 8 8 9 8 8 9 32 33 31 30 34
    85 64 65 53 51 51 53 54 85 84 77 86 62 57 56 67 94 80 61 68 67 48 48 48
    8 8 10 10 10 11 11 15 10 9 10 8 8 8 11 10 17 18 22 19 12 29 26 43
    45 36 23 18 11 21 38 49 32 39 42 30 54 50 28 66 76 27 18 20 15 14 11 8
    """.split()
]


def _findings(count: int, past: Sequence[int], *, runs_before: int = 0) -> list[str]:
    """What the rule says about *count* after the runs *past*, the oldest one *runs_before* runs after ``START``."""
    times = [START + timedelta(minutes=30 * (runs_before + n)) for n in range(len(past) + 1)]
    history = [{"t": time.isoformat(), "raw": {"wl-stoerungen": value}} for time, value in zip(times, past, strict=False)]
    findings = fw.check_sources(fw.SourceSample(raw={"wl-stoerungen": count}), history, times[-1])
    assert {(f.rule_id, f.subject) for f in findings} <= {("quelle-einbruch", "wl-stoerungen")}
    return [f.text for f in findings]


def test_a_level_that_falls_for_good_is_reported_in_its_first_two_nights() -> None:
    loud: dict[str, str] = {}
    for run in range(WEEK, len(WL_DISRUPTIONS)):
        for text in _findings(WL_DISRUPTIONS[run], WL_DISRUPTIONS[run - WEEK : run], runs_before=run - WEEK):
            loud[f"{(START + timedelta(minutes=30 * run)).astimezone(fw.VIENNA):%d.%m. %H:%M}"] = text
    assert list(loud)[0] == "12.12. 02:30"
    assert loud["12.12. 02:30"] == "11 Meldungen, in schwachen Stunden sonst 26"
    assert [time for time in loud if time > "12.12. 12"][0] == "12.12. 23:30"
    assert list(loud)[-1] == "13.12. 07:00"


def test_an_empty_answer_is_found_at_any_hour() -> None:
    for run in range(WEEK, len(WL_DISRUPTIONS), 7):
        for count in (0, 1):
            assert _findings(count, WL_DISRUPTIONS[run - WEEK : run]), (run, count)


def test_one_low_answer_does_not_blind_the_rule() -> None:
    """With the lowest count of the week as the level, only an empty answer would still be found."""
    week = WL_DISRUPTIONS[:WEEK]
    week[100] = 1
    assert _findings(12, week) == ["12 Meldungen, in schwachen Stunden sonst 26"]
    assert _findings(13, week) == []


def test_very_quiet_nights_do_not_end_the_watch() -> None:
    """WL's nights since 14.12.2026. Whether a source is large enough is up to its median, not to its quiet hours."""
    week = ([8] * 20 + [20] * 28) * 7
    assert _findings(3, week) == ["3 Meldungen, in schwachen Stunden sonst 8"]
    assert _findings(4, week) == []


def test_a_source_with_few_entries_stays_silent() -> None:
    assert _findings(0, [9] * WEEK) == []
    assert _findings(0, [10] * WEEK) == ["0 Meldungen, in schwachen Stunden sonst 10"]


def test_a_source_counted_once_so_far_is_compared_with_that_count() -> None:
    now = START + timedelta(days=1)
    history: list[dict[str, object]] = [{"t": (now - timedelta(minutes=30 * n)).isoformat(), "raw": {}} for n in range(1, 40)]
    history[-1]["raw"] = {"oebb": 165}
    findings = fw.check_sources(fw.SourceSample(raw={"oebb": 20}), history, now)
    assert [f.text for f in findings] == ["20 Meldungen, in schwachen Stunden sonst 165"]

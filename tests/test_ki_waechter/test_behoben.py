# ruff: noqa: S603, S607
"""Inzwischen behoben: ein Fund, den eine Code-Änderung im Lauf des Tages aus dem
neuesten Text seiner Meldung genommen hat, steht im Bericht und öffnet kein Issue.

Michael, Karte vom 30.12.2026 („Ja, als Klasse bauen“), nach Issue #2290: „U6 of“
stand nur in der Fassung von 29.12. 15:11, #2284 war um 15:26 gemergt. Beschreibung
in ``docs/reference/ki_waechter.md``, „Inzwischen behoben“.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from scripts import ki_waechter as kw
from src.ki_waechter.audit import Finding, fixed_since

from ._support import _answer, _git, _write_feeds

_OLD = "You can reach Neue Donau with the U6 of Floridsdorf. [Until 15.03.2027]"
_NEW = "You can reach Neue Donau with the U6 from Floridsdorf. [Until 15.03.2027]"
_DE = "Sie erreichen Neue Donau mit der U6 von Floridsdorf. [Bis 15.03.2027]"


def _prep(texts: list[tuple[str, list[int], str | None]], codes: list[str], guids: list[str] | None = None) -> kw.Prepared:
    """A day of ``len(codes)`` feed versions; each text: (EN text, its versions, or None for no English)."""
    versions = [
        kw.Version(n, f"c{n}", "", f"Tue, 29 Dec 2026 {14 + n}:00:00 +0100", 10, 10, code)
        for n, code in enumerate(codes, 1)
    ]
    items = [
        kw.FeedItem(nr, (guids or [])[nr - 1] if guids else "g-u6", "U6: Neue Donau Bahnsteigsanierung", _DE,
                    "U6: Neue Donau platform renovation" if en is not None else None, en, list(seen))
        for nr, (en, seen, _) in enumerate(texts, 1)
    ]
    return kw.Prepared("c9", 24.0, versions, {}, {}, items)


_U6 = {"nr": 1, "klasse": "F6", "feed": "EN", "feed_zitat": "U6 of", "erwartet": "U6 from",
       "begruendung": "„von Floridsdorf“ heißt „from Floridsdorf“."}


def test_a_finding_a_code_change_took_away_is_fixed_and_opens_no_issue() -> None:
    prep = _prep([(_OLD, [1], None), (_NEW, [2, 3], None)], ["a", "b", "b"])
    verdict = kw.verify(_answer(_U6, geprueft=(1, 2)), prep)
    assert not verdict.findings and not verdict.rejected
    assert [(e.finding.nr, e.newest) for e in verdict.fixed] == [(1, 2)]


def test_without_a_code_change_the_source_changed_the_text_and_the_finding_stands() -> None:
    """Replay 30.12.2026: four of seven vanished quotes were WL rewrites („13:50 uhr.“, „Linie U1:Fahrtbehinderung“)."""
    prep = _prep([(_OLD, [1], None), (_NEW, [2, 3], None)], ["a", "a", "b"])
    verdict = kw.verify(_answer(_U6, geprueft=(1, 2)), prep)
    assert [f.nr for f in verdict.findings] == [1] and not verdict.fixed
    # Outside git (working tree) there is no code to compare: the finding stands.
    blank = _prep([(_OLD, [1], None), (_NEW, [2, 3], None)], ["", "", ""])
    assert [f.nr for f in kw.verify(_answer(_U6), blank).findings] == [1]
    half = _prep([(_OLD, [1], None), (_NEW, [2, 3], None)], ["", "b", "b"])
    assert [f.nr for f in kw.verify(_answer(_U6), half).findings] == [1]
    # The change that counts is the one where the quote went: here WL rewrote at 1 -> 2, the code changed later.
    later = _prep([(_OLD, [1], None), (_NEW, [2], None), (_NEW.replace("[Until", "Now. [Until"), [3], None)],
                  ["a", "a", "b"])
    assert [f.nr for f in kw.verify(_answer(_U6), later).findings] == [1]


def test_the_finding_stands_while_a_later_text_still_shows_the_quote() -> None:
    still = _prep([(_OLD, [1], None), (_OLD.replace("[Until", "Today. [Until"), [2, 3], None)], ["a", "b", "b"])
    assert [f.nr for f in kw.verify(_answer(_U6), still).findings] == [1]
    # Also when only a text between the two shows it again.
    between = _prep([(_OLD, [1], None), (_OLD + " ", [2], None), (_NEW, [3], None)], ["a", "b", "c"])
    between.items[1].en_description = _OLD.replace("[Until", "Now. [Until")
    assert [f.nr for f in kw.verify(_answer(_U6), between).findings] == [1]


def test_the_finding_stands_when_its_item_left_the_feed_or_is_the_newest_text() -> None:
    gone = _prep([(_OLD, [1], None), (_NEW, [2], None)], ["a", "b", "b"])
    assert [f.nr for f in kw.verify(_answer(_U6), gone).findings] == [1]
    newest = _prep([(_NEW, [1], None), (_OLD, [2, 3], None)], ["a", "b", "b"])
    assert [f.nr for f in kw.verify(_answer({**_U6, "nr": 2}), newest).findings] == [2]


def test_the_finding_stands_when_the_newest_text_has_no_english() -> None:
    prep = _prep([(_OLD, [1], None), (None, [2, 3], None)], ["a", "b", "b"])
    assert [f.nr for f in kw.verify(_answer(_U6), prep).findings] == [1]


def test_a_cut_quote_is_compared_without_its_cut() -> None:
    """„between rear …“ stands while a later text still reads „between rear Zollamtsstraße …“."""
    old = "Line 1: diversion between rear … [On Thu 31.12.]"
    prep = _prep([(old, [1], None), ("Line 1: diversion between rear Zollamtsstraße … [On Thu 31.12.]", [2, 3], None)],
                 ["a", "b", "b"])
    finding = Finding(1, "F6", "EN", "between rear …", "between Hintere", "Straßenname")
    assert fixed_since(finding, prep, {i.nr: i for i in prep.items}) is None
    fixed = _prep([(old, [1], None), ("Line 1: diversion between Hintere … [On Thu 31.12.]", [2, 3], None)],
                  ["a", "b", "b"])
    assert fixed_since(finding, fixed, {i.nr: i for i in fixed.items}) is fixed.items[1]


def test_a_quote_from_the_time_line_and_a_duplicate_always_stand() -> None:
    prep = _prep([(_OLD, [1], None), (_NEW.replace("15.03.2027", "16.03.2027"), [2, 3], None)], ["a", "b", "b"])
    items = {i.nr: i for i in prep.items}
    # The time line changes on its own: a quote from it is never fixed by the code.
    assert fixed_since(Finding(1, "F2", "EN", "Until 15.03.2027", "x", "y"), prep, items) is None
    assert fixed_since(Finding(1, "F1", "EN", "U6 of", "x", "y", nr2=2), prep, items) is None
    assert fixed_since(Finding(1, "F6", "EN", "U6 of", "x", "y"), prep, items) is prep.items[1]


def test_a_standing_finding_of_the_same_item_and_class_wins_over_a_fixed_one() -> None:
    prep = _prep([(_OLD, [1], None), (_NEW, [2, 3], None)], ["a", "b", "b"])
    other = {**_U6, "feed_zitat": "reach Neue Donau", "erwartet": "get to Neue Donau"}
    verdict = kw.verify(_answer(_U6, other), prep)
    assert [f.feed_zitat for f in verdict.findings] == ["reach Neue Donau"] and not verdict.fixed


def test_report_and_result_count_fixed_findings_apart(tmp_path: Path) -> None:
    prep = _prep([(_OLD, [1], None), (_NEW, [2, 3], None)], ["a", "b", "b"])
    verdict = kw.verify(_answer(_U6, geprueft=(1, 2)), prep)
    report = kw.render_report(prep, verdict, datetime(2026, 12, 30, 14, 6, tzinfo=UTC), "m", "")
    assert "- Ergebnis: keine Funde, 1 inzwischen behoben" in report
    assert "| behoben 1 |" in report and "## Inzwischen behoben (kein Issue)" in report
    assert "### Behoben 1: Englisch falsch (F6, EN, Meldung 1)" in report
    assert "Neuester Text derselben Meldung: Meldung 2, im Feed 29.12. 16:00 bis 29.12. 17:00 (zuletzt im Feed)" in report
    work = tmp_path / "w"
    work.mkdir()
    (work / "eingabe.json").write_text(json.dumps(kw.asdict(prep)), encoding="utf-8")
    text = json.dumps({"geprueft": [1, 2], "funde": [_U6], "vermutungen": []})
    (work / "antwort.json").write_text(json.dumps({"ok": True, "model": "m", "text": text}), encoding="utf-8")
    assert kw.main(["verify", "--dir", str(work)]) == 0
    result = json.loads((work / "ergebnis.json").read_text(encoding="utf-8"))
    # The workflow opens an issue on "funde" only.
    assert result["funde"] == 0 and result["behoben"] == 1 and result["titel"] == []


def test_each_feed_version_carries_the_tree_of_src(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.org")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "cache" / "wl_x").mkdir(parents=True)
    (tmp_path / "cache" / "wl_x" / "events.json").write_text("[]", encoding="utf-8")
    (tmp_path / "src").mkdir()
    rows_old = [("U6: Neue Donau", "Mit der U6 von Floridsdorf.", "g1")]
    steps = [("2026-12-29T15:11:00+01:00", "alt", "Tue, 29 Dec 2026 15:11:00 +0100"),
             ("2026-12-29T15:30:00+01:00", "neu", "Tue, 29 Dec 2026 15:30:00 +0100"),
             ("2026-12-29T16:00:00+01:00", "neu", "Tue, 29 Dec 2026 16:00:00 +0100")]
    for when, code, built in steps:
        (tmp_path / "src" / "rules.py").write_text(f"RULE = {code!r}\n", encoding="utf-8")
        _write_feeds(tmp_path, rows_old, rows_old, built)
        _git(tmp_path, "add", "-A")
        _git(tmp_path, "commit", "-q", "-m", "chore: update cycle", when=when)
    prep = kw.prepare(kw.git_snapshots(tmp_path, "HEAD", 24), "head", 24)
    codes = [v.code for v in prep.versions]
    assert all(codes) and codes[0] != codes[1] == codes[2]

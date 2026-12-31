"""KI-Wächter, the check side: each finding of the model checked mechanically, and the audit file.

Moved verbatim out of ``scripts/ki_waechter.py`` (700-line rule); the
command line and the Gemini client stay there. See
``docs/reference/ki_waechter.md``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.ki_waechter.inputs import (
    CLASSES,
    MIN_QUOTE_CHARS,
    VIENNA,
    FeedItem,
    Prepared,
    _n,
    _vienna,
    free_text,
    line_keys,
    normalize,
    visible,
)
from src.utils.files import loads_finite
# GitHub Pages renders the report under docs/ with Liquid (src/utils/liquid.py).
from src.utils.liquid import liquid_safe


_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


# --- checking the model's answer ------------------------------------------------


@dataclass
class Finding:
    nr: int
    klasse: str
    feed: str
    feed_zitat: str
    erwartet: str
    begruendung: str
    quelle_zitat: str = ""
    nr2: int | None = None
    feed_zitat2: str = ""


@dataclass
class Rejected:
    raw: dict[str, Any]
    grund: str


@dataclass
class Fixed:
    """A proven finding whose quote the newest text of the same item no longer shows."""

    finding: Finding
    newest: int


@dataclass
class Verdict:
    findings: list[Finding]
    rejected: list[Rejected]
    hypotheses: list[str]
    checked: list[int]
    fixed: list[Fixed] = field(default_factory=list)


def extract_answer(result_text: str) -> dict[str, Any]:
    """The JSON object of the model's final answer (last fenced block, else the outermost braces)."""
    blocks = _JSON_FENCE_RE.findall(result_text or "")
    candidates = list(reversed(blocks))
    start, end = (result_text or "").find("{"), (result_text or "").rfind("}")
    if start != -1 and end > start:
        candidates.append(result_text[start:end + 1])
    for candidate in candidates:
        try:
            data = loads_finite(candidate)
        except (ValueError, RecursionError):
            continue
        if isinstance(data, dict):
            return data
    raise ValueError("Antwort der KI enthält kein JSON-Objekt")


def _item_text(item: FeedItem, feed: str) -> str:
    if feed == "EN":
        return f"{item.en_title or ''} {item.en_description or ''}"
    return f"{item.title} {item.description}"


_TIME_LINE_RE = re.compile(r"\[[^\[\]]*\]\s*$")

# The measure of a text, as the words it can stand in: a cut behind one of them is decided, not F2
# (Michael, 05.11.2026, „Wortweise bleibt“; runs 296 and 302 reported such cuts all the same).
CORE_WORDS = {
    "DE": ("umleit", "kurzführung", "kein betrieb", "fahrtbehinderung", "nicht fahren", "fährt nicht", "fahren nicht",
           "entfällt", "entfallen", "fällt aus", "fallen aus", "ausfall", "hält nicht", "halten nicht",
           "nicht einhalten", "betrieb ab", "ersatzverkehr", "verspätung", "intervalle", "busse halten", "züge halten"),
    "EN": ("diver", "short-running", "short service", "no service", "service obstruction", "cannot run", "not run",
           "cancel", "does not stop", "do not stop", "service from", "replacement service", "delay", "interval",
           "buses stop", "trains stop"),
}


def _body_and_time_line(text: str) -> tuple[str, str]:
    """A feed text without its time line, and the time line (the bracket at its end)."""
    match = _TIME_LINE_RE.search(text)
    return (text[: match.start()], match.group(0)) if match else (text, "")


def _ends_its_sentence(description: str) -> bool:
    """Whether the text before its time line ends with a finished sentence (no cut „…“, not only the time line)."""
    body = _body_and_time_line(description)[0].strip()
    return bool(body) and not body.endswith("…") and body[-1] in ".!?"


def _measure_before_cut(quote: str, description: str, feed: str) -> str:
    """The measure word that stands before the cut an F2 quote ends at; empty when none does."""
    if not quote.endswith("…") or quote.endswith("→ …"):
        return ""
    body, _ = _body_and_time_line(description)
    before = body[: body.rfind("…")] if "…" in body else ""
    for stem in CORE_WORDS[feed]:
        match = re.search(rf"\S*{re.escape(stem)}\S*", before, re.IGNORECASE)
        if match:
            return match.group(0).strip(".,;:")
    return ""


# A relocation's measure is its new stop, which a title says with this word („Haltestelle verlegt zur …“).
_TITLE_RELOCATION = {"DE": ("verleg",), "EN": ("relocat", "moved")}


def _measure_in_title(title: str, description: str, feed: str) -> str:
    """The measure word of a title over a text that is only its time line; empty when there is none or more text.

    WL's display text whole in the title („11: Züge halten bei Linie O Richtung Raxstraße“) leaves the
    text only its time line, since a text that repeats the title falls away (since 19.09.2026). Operator
    decision 2026-12-31 „Feed bleibt, Wächter schweigt“: that is no F2 while the title names the measure;
    „5B: Bauarbeiten“ over „[Seit heute]“ names none and stays one.
    """
    if _body_and_time_line(description)[0].strip():
        return ""
    head = title.split(": ", 1)[1] if ": " in title else title
    for stem in (*CORE_WORDS[feed], *_TITLE_RELOCATION[feed]):
        match = re.search(rf"\S*{re.escape(stem)}\S*", head, re.IGNORECASE)
        if match:
            return match.group(0).strip(".,;:*")
    return ""


def _contains(haystack: str, quote: str) -> bool:
    needle = normalize(quote).strip("„“\"' ")
    return len(needle) >= MIN_QUOTE_CHARS and needle in normalize(haystack)


def _header_error(klasse: str, feed: str, item: FeedItem) -> str:
    """Why the class and the feed of a finding cannot go together with its item; empty when they can."""
    if feed not in ("DE", "EN"):
        return "Feed muss DE oder EN sein"
    if klasse == "F6" and feed != "EN":
        return "F6 gilt nur für den englischen Feed"
    if klasse in ("F1", "F3", "F4") and feed != "DE":
        # A title against its text stands in both languages alike and counts once (run 290, 05.11.2026).
        return f"{klasse} gilt nur für den deutschen Feed"
    if feed == "EN" and item.en_title is None:
        return "die Meldung fehlt im englischen Feed"
    return ""


def _quote_error(finding: Finding, item: FeedItem) -> str:
    """Why the feed quote of a finding does not prove it; empty when it does."""
    klasse, feed = finding.klasse, finding.feed
    if klasse != "F2" and finding.feed_zitat.endswith("…"):
        # What the cut to 180 characters takes away is at most a lost core statement (runs 290, 291, 05.11.2026).
        return "Zitat endet an der Kürzung; eine Kürzung ist höchstens F2"
    text = _item_text(item, feed)
    if not _contains(text, finding.feed_zitat):
        return f"Zitat steht nicht wörtlich in Meldung {finding.nr} ({feed})"
    body, time_line = _body_and_time_line(text)
    if klasse != "F2" and _contains(time_line, finding.feed_zitat) and not _contains(body, finding.feed_zitat):
        # The time line is the code's, not the operator's; only a text that is nothing else is a finding (run 302).
        return "Zitat aus der Zeitzeile; sie schreibt der Code und ist kein Fund"
    if klasse == "F2":
        description = item.description if feed == "DE" else item.en_description or ""
        if _ends_its_sentence(description):
            # A text that ends its sentence is complete; F2 needs a cut, a broken sentence or a time line alone (run 318).
            return ("Der Text endet mit einem vollständigen Satz; ein F2 braucht eine Kürzung, einen abgebrochenen Satz "
                    "oder nur die Zeitzeile")
        word = _measure_before_cut(finding.feed_zitat, description, feed)
        if word:
            return f"Kernaussage „{word}“ steht vor der Kürzung; eine Kürzung dahinter ist entschieden"
        title = item.title if feed == "DE" else item.en_title or ""
        word = _measure_in_title(title, description, feed)
        if word:
            return f"Der Titel nennt die Maßnahme „{word}“; ein Text nur aus der Zeitzeile darunter ist entschieden"
    return ""


def _source_error(finding: Finding, prep: Prepared, item: FeedItem) -> str:
    """Why the sources of the item do not prove an F3; empty when they do."""
    sources = prep.source_text(item)
    if not _contains(sources, finding.quelle_zitat):
        return f"Quellzitat steht nicht wörtlich in den Quellen von Meldung {finding.nr}"
    if _contains(sources, finding.feed_zitat):
        # A fact a source names as the feed does is the source's; an F3 needs one that names it differently (run 315).
        return f"Feedzitat steht so in einer Quelle von Meldung {finding.nr}; ein F3 braucht eine Quelle, die anders lautet"
    return ""


def _duplicate_error(finding: Finding, raw: Mapping[str, Any], items: Mapping[int, FeedItem]) -> str:
    """Why an F1 names no proven second item; empty when it does (then nr2 and feed_zitat2 are set)."""
    nr = finding.nr
    item = items[nr]
    nr2 = raw.get("nr2")
    if not isinstance(nr2, int) or nr2 not in items or nr2 == nr:
        return "F1 braucht eine zweite, andere Meldung"
    finding.nr2 = nr2
    if line_keys(item.title) != line_keys(items[nr2].title):
        # Two lines one incident hits are two items by the feed's rules (run 306, 05.11.2026).
        return f"Meldung {nr} und {nr2} nennen verschiedene Linien; ein F1 braucht dieselben"
    finding.feed_zitat2 = normalize(str(raw.get("feed_zitat2") or ""))
    if not _contains(_item_text(items[nr2], "DE"), finding.feed_zitat2):
        return f"Zitat der zweiten Meldung steht nicht wörtlich in Meldung {nr2}"
    if items[nr2].guid == item.guid or not set(item.versions) & set(items[nr2].versions):
        return f"Meldung {nr} und {nr2} standen nie gleichzeitig im Feed"
    return ""


def _check_one(raw: Mapping[str, Any], prep: Prepared, items: Mapping[int, FeedItem]) -> Finding | str:
    klasse = str(raw.get("klasse") or "").upper()
    feed = str(raw.get("feed") or "").upper()
    nr = raw.get("nr")
    if klasse not in CLASSES:
        return f"Klasse „{klasse}“ gibt es nicht"
    if not isinstance(nr, int) or nr not in items:
        return "keine gültige Meldungsnummer"
    item = items[nr]
    error = _header_error(klasse, feed, item)
    if error:
        return error
    finding = Finding(
        nr=nr,
        klasse=klasse,
        feed=feed,
        feed_zitat=normalize(str(raw.get("feed_zitat") or "")),
        erwartet=free_text(raw.get("erwartet")),
        begruendung=free_text(raw.get("begruendung")),
        quelle_zitat=normalize(str(raw.get("quelle_zitat") or "")),
    )
    error = _quote_error(finding, item)
    if error:
        return error
    if klasse == "F3":
        error = _source_error(finding, prep, item)
        if error:
            return error
    if klasse == "F1":
        error = _duplicate_error(finding, raw, items)
        if error:
            return error
    if not finding.erwartet.strip():
        if klasse != "F1":
            return "kein erwarteter Text"
        # A duplicate has no text to expect: its proof is the two quotes (run 288, 05.11.2026).
        finding.erwartet = "nur eine Meldung"
    return finding


def _texts_after(prep: Prepared, item: FeedItem) -> list[FeedItem]:
    """The later texts of the item's GUID, oldest first."""
    last = item.versions[-1]
    later = [other for other in prep.items if other.guid == item.guid and other.versions[0] > last]
    return sorted(later, key=lambda other: other.versions[0])


def fixed_since(finding: Finding, prep: Prepared, items: Mapping[int, FeedItem]) -> FeedItem | None:
    """The newest text of the finding's item when a code change took the quote away; None while the finding stands.

    The prompt has the model report an error once, at the first text of an
    item (rule 8), so a fix merged inside the 24 hours left the error in the
    older texts only and the next day's run reported it again (#2290: „U6 of“
    of 29.12. 15:11, fixed 15:26 by #2284; Michael's card 30.12.2026, „Ja,
    als Klasse bauen“). A finding counts as fixed only when all of this holds:
    the item still stands in the newest feed version with another text (and
    with an English one for an EN finding); the quote, without its cut „…“,
    stands in the title or text of the found text, not in its time line,
    which changes on its own; no later text of the item shows it (title and
    text, time line included); and ``src/`` changed between the found text's
    last version and the next text's first. Without that code change the
    source changed the text and the class stands (replay of 39 reports,
    30.12.2026: four of seven findings whose quote was gone were such WL
    rewrites, among them „13:50 uhr.“ and „Linie U1:Fahrtbehinderung“). A
    duplicate (F1, two items) always stands.
    """
    if finding.klasse == "F1":
        return None
    item = items[finding.nr]
    later = _texts_after(prep, item)
    newest = later[-1] if later else None
    if newest is None or len(prep.versions) not in newest.versions:
        return None
    if finding.feed == "EN" and newest.en_title is None:
        return None
    quote = finding.feed_zitat.strip().strip("…").strip()
    title, description = (item.en_title or "", item.en_description or "") if finding.feed == "EN" else (
        item.title, item.description)
    if not _contains(f"{title} {_body_and_time_line(description)[0]}", quote):
        return None
    if any(_contains(_item_text(text, finding.feed), quote) for text in later):
        return None
    before = prep.versions[item.versions[-1] - 1].code
    after = prep.versions[later[0].versions[0] - 1].code
    if not before or not after or before == after:
        return None
    return newest


def verify(answer: Mapping[str, Any], prep: Prepared) -> Verdict:
    items = {item.nr: item for item in prep.items}
    findings: list[Finding] = []
    rejected: list[Rejected] = []
    fixed: dict[tuple[object, ...], Fixed] = {}
    # One finding per item (GUID), class and feed: one error in several texts
    # of the item (a time line changed in between), several places of one class
    # in one text and one error quoted at two lengths by the two answers. A
    # duplicate (F1) is one finding for its pair of items, whichever comes first.
    seen: set[tuple[object, ...]] = set()
    for raw in answer.get("funde") or []:
        if not isinstance(raw, dict):
            continue
        result = _check_one(raw, prep, items)
        if isinstance(result, str):
            rejected.append(Rejected(dict(raw), result))
            continue
        key: tuple[object, ...] = (items[result.nr].guid, result.klasse, result.feed)
        if result.klasse == "F1" and result.nr2 is not None:
            key = ("F1", frozenset({items[result.nr].guid, items[result.nr2].guid}))
        newest = fixed_since(result, prep, items)
        if newest is not None:
            # Fixed during the day: in the report, no issue; a standing finding of the same key wins.
            fixed.setdefault(key, Fixed(result, newest.nr))
        elif key not in seen:
            seen.add(key)
            findings.append(result)
    hypotheses = [free_text(h) for h in answer.get("vermutungen") or [] if str(h).strip()][:3]
    checked = sorted({n for n in answer.get("geprueft") or [] if isinstance(n, int) and n in items})
    gone = [entry for key, entry in fixed.items() if key not in seen]
    return Verdict(findings, rejected, hypotheses, checked, gone)


# --- the audit file ----------------------------------------------------------------


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


_CACHE_NAMES = {"wl": "WL", "oebb": "ÖBB", "baustellen": "Baustellen"}


def render_report(prep: Prepared, verdict: Verdict, now: datetime, model: str, run_url: str) -> str:
    local = now.astimezone(VIENNA)
    by_item: dict[int, list[str]] = {}
    for n, finding in enumerate(verdict.findings, 1):
        by_item.setdefault(finding.nr, []).append(f"Fund {n}")
        if finding.nr2 is not None:
            by_item.setdefault(finding.nr2, []).append(f"Fund {n}")
    for n, entry in enumerate(verdict.fixed, 1):
        by_item.setdefault(entry.finding.nr, []).append(f"behoben {n}")
    result = (
        "keine Funde" if not verdict.findings
        else f"{len(verdict.findings)} {'Fund' if len(verdict.findings) == 1 else 'Funde'}"
    )
    if verdict.fixed:
        result += f", {len(verdict.fixed)} inzwischen behoben"
    caches = ", ".join(f"{_CACHE_NAMES.get(k, k)} {v}" for k, v in sorted(prep.cache_counts.items()))
    first, last = prep.versions[0], prep.versions[-1]
    window = f"{_vienna(first.built_de, '%d.%m.%Y %H:%M')} bis {_vienna(last.built_de, '%d.%m.%Y %H:%M')}"
    out = [
        f"# KI-Wächter {local:%d.%m.%Y}",
        "",
        f"- Lauf: {local:%d.%m.%Y %H:%M} Wiener Zeit, Commit {prep.commit}, Modell {model}"
        + (f", [Lauf]({run_url})" if run_url else ""),
        (f"- Zeitraum: Feed gebaut {window} Wiener Zeit, {_n(len(prep.versions), 'Fassung', 'Fassungen')}, "
         f"{_n(prep.count_items, 'Meldungstext', 'verschiedene Meldungstexte')} von "
         f"{_n(len({i.guid for i in prep.items}), 'Meldung', 'Meldungen')}"),
        f"- Zuletzt: {last.count_de} Meldungen DE, {last.count_en} EN; Ereignisse im Cache: {caches}",
        f"- Geprüft: {len(verdict.checked)} von {prep.count_items} Meldungstexten",
        f"- Ergebnis: {result}",
        "",
        "## Geprüfte Meldungen",
        "",
        "| # | Titel (DE) | GUID (Ende) | Im Feed | Quelle im Cache | Ergebnis |",
        "|---|---|---|---|---|---|",
    ]
    for item in prep.items:
        status = ", ".join(by_item.get(item.nr, [])) or ("OK" if item.nr in verdict.checked else "nicht geprüft")
        source = prep.sources[item.own_sources[0]]["titel"] if item.own_sources else "nicht gefunden"
        out.append(
            f"| {item.nr} | {_cell(item.title)} | {_cell(item.guid[-12:])} | {_cell(visible(prep, item))} "
            f"| {_cell(source)} | {status} |"
        )
    out += ["", "## Funde", ""]
    if not verdict.findings:
        out.append("Keine.")
    for n, finding in enumerate(verdict.findings, 1):
        item = prep.items[finding.nr - 1]
        out += [
            f"### Fund {n}: {CLASSES[finding.klasse]} ({finding.klasse}, {finding.feed}, Meldung {finding.nr})",
            "",
            f"- Meldung: {item.title} (GUID …{item.guid[-12:]})",
            f"- Im Feed ({finding.feed}): „{finding.feed_zitat}“",
        ]
        if finding.nr2 is not None:
            out.append(f"- Zweite Meldung {finding.nr2}: „{finding.feed_zitat2}“")
        if finding.quelle_zitat:
            out.append(f"- Quelle: „{finding.quelle_zitat}“")
        out += [f"- Erwartet: {finding.erwartet}", f"- Begründung: {finding.begruendung}", ""]
    if verdict.fixed:
        out += ["", "## Inzwischen behoben (kein Issue)", ""]
    for n, entry in enumerate(verdict.fixed, 1):
        finding, newest = entry.finding, prep.items[entry.newest - 1]
        item = prep.items[finding.nr - 1]
        out += [
            f"### Behoben {n}: {CLASSES[finding.klasse]} ({finding.klasse}, {finding.feed}, Meldung {finding.nr})",
            "",
            f"- Meldung: {item.title} (GUID …{item.guid[-12:]}), im Feed {visible(prep, item)}",
            f"- Im Feed ({finding.feed}): „{finding.feed_zitat}“",
        ]
        if finding.quelle_zitat:
            out.append(f"- Quelle: „{finding.quelle_zitat}“")
        out += [
            f"- Erwartet: {finding.erwartet}",
            f"- Begründung: {finding.begruendung}",
            f"- Neuester Text derselben Meldung: Meldung {newest.nr}, im Feed {visible(prep, newest)}; "
            "das Zitat steht dort nicht mehr",
            "",
        ]
    if verdict.rejected:
        out += ["", "## Nicht belegt (vom Skript verworfen, keine Funde)", ""]
        out += [
            (f"- Meldung {free_text(r.raw.get('nr', '?'))[:4]}, {free_text(r.raw.get('klasse', '?'))[:4]}: {r.grund}. "
             f"Zitat: „{free_text(r.raw.get('feed_zitat'))[:160]}“")
            for r in verdict.rejected
        ]
    if verdict.hypotheses:
        out += ["", "## Vermutungen der KI (keine Funde)", ""]
        out += [f"- {h}" for h in verdict.hypotheses]
    out += [
        "",
        "---",
        ("Erstellt von `scripts/ki_waechter.py` (Tabelle, Kopf und Prüfung der Zitate) und Gemini "
         "(Lesen und Vergleichen); Regeln in `scripts/ki_waechter_prompt.md`, Ablauf in "
         "`docs/reference/ki_waechter.md`. Der Feed wird nicht verändert."),
        "",
    ]
    return liquid_safe("\n".join(out))

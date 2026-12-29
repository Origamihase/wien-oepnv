"""The text of a merged WL entry: consequences, incidents and their causes.

Moved verbatim from ``src/build_feed.py`` (700-line rule, Etappe 8); ``src.build_feed``
re-exports every name that src/, scripts/ or the tests read from it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime, UTC
from typing import cast

from ..feed_types import FeedItem
from ..providers.wl_plausibility import incident_begin

from .abbreviations import without_full_stop
from .base import _SENTENCE_SPLIT_RE, _to_utc
from .time_line import _wl_incident_start
from .title_words import _HINDRANCE, _as_sentence, _rendered_title, _then_sentence
from .wl_causes import _cause_key
from .wl_tickers import (
    _WL_STOCK_SENTENCE_RE, _TickerPart, _chosen_cause, _distinct_messages, _known_incident, _message_tokens,
    _publication_key, _shared_openings, _telling_long_message, _ticker_part, _ticker_prefix, _ticker_text, _twin_labels,
    _union_prefix, _without_cause,
)

__all__ = [
    "_LONG_MESSAGE_TAIL_RE", "_RIDER_CONSEQUENCE_RE", "_said_already", "_unsaid", "_incident_entry", "_incident_start",
    "_title_cause", "_combined_incidents",
]


def _span_group(merged: FeedItem, members: Sequence[FeedItem]) -> None:
    """Give *merged* the time span of its group.

    The start stays the lead's: WL can reuse an old ticker for a new
    incident, and its start must not spread to the group (25 on 2026-09-27:
    a breakdown that morning under "23.09.2026 – 27.09.2026").
    """
    ends = [e for e in (m.get("ends_at") for m in members) if isinstance(e, datetime)]
    # An open end of one member keeps the incident open.
    merged["ends_at"] = max(ends, key=_to_utc) if len(ends) == len(members) else None
    published = [p for p in (m.get("pubDate") for m in members) if isinstance(p, datetime)]
    incidents = [s for s in map(_wl_incident_start, members) if s is not None]
    if incidents:
        merged["_incident_start"] = min(incidents, key=_to_utc)
    if published:
        # A ticker WL rewrote for this incident keeps an old start
        # (``wl_plausibility.incident_begin``).
        merged["pubDate"] = incident_begin(min(published, key=_to_utc), _wl_incident_start(merged))


def _merged_ticker(members: Sequence[FeedItem]) -> FeedItem:
    """One item for the WL disruptions *members* (publication order, lead first)."""
    lead = members[0]
    merged = cast(FeedItem, dict(lead))
    _span_group(merged, members)
    long_message = _telling_long_message(members)
    if long_message is not None:
        # WL's own text stands, and the tickers keep what it does not say
        # (``_with_consequences``): "Betrieb ab Mühlbreiten" of 64A on
        # 2026-10-01 stood nowhere else. The cause a display names beside it
        # stays out of title and text, it read as a second cause (48A on
        # 2026-09-27: "Falschparker" over "Grund: Fremder Verkehrsunfall").
        # Until 2026-11-06 such a ticker stayed out whole, with its measure:
        # "12: Polizeieinsatz" lost "Betrieb ab Spitalgasse" and "Züge halten
        # bei Linie 37-42" of the display's "Verkehrsunfall" (2026-11-05
        # 17:57, one incident; ``_announced``).
        others = [m for m in members if m is not long_message]
        stands = _with_consequences(long_message, others) if others else long_message
        union = _union_prefix(members)
        title = str(stands.get("title") or "")
        # Twins of several lines (see ``_join_twin_groups``) stand under all of them.
        merged["title"] = f"{union}{title[len(_ticker_prefix(title)):]}" if union else title
        merged["description"] = str(stands.get("description") or "")
        return merged
    union = _union_prefix(members)
    shown, labels = _twin_labels(members, union)
    parts = _known_incident([_ticker_part(member) for member in shown])
    chosen = _chosen_cause(parts)
    lead_title = _rendered_title(lead)
    prefix = union or _ticker_prefix(lead_title)
    if chosen:
        cause = next(part.cause for part in parts if part.cause.casefold() == chosen)
        title = f"{prefix}{cause}"
    else:
        title = f"{prefix}{lead_title[len(_ticker_prefix(lead_title)):]}"
    candidates: list[str] = []
    for part, label in zip(parts, labels, strict=True):
        if part.cause and _cause_key(part.cause) != _cause_key(chosen):
            candidates.append(label + part.body)  # WL's wording keeps the other cause with its consequence
        elif part.consequence:
            candidates.append(label + _without_cause(part.consequence, chosen))
        if part.extra:
            candidates.append(part.extra)
    messages = _shared_openings(_distinct_messages(candidates, title))
    merged["title"] = title
    # One sentence: the summary keeps at most two (``_SENTENCE_SPLIT_RE``), and
    # three short consequences would lose the third. The 180-character cap
    # still applies; the order is WL's. An abbreviation keeps its period
    # ("Dörfelstr.; Betrieb ab …", ``without_full_stop``), and a sentence
    # closed by WL is not closed twice ("Busse halten bei 13A!." on the N46
    # item of 2026-10-28).
    merged["description"] = _as_sentence("; ".join(without_full_stop(m) for m in messages)) if messages else ""
    return merged


# A WL long message names the measure first, then the advice, the expected
# end and the cause: "Betrieb nur zwischen Schottenring U und Stephansplatz U.
# Voraussichtliche Dauer: 14:45 Uhr. Grund: Polizeieinsatz …". The sentence
# split cannot see the end behind "U.", these openings can.
_LONG_MESSAGE_TAIL_RE = re.compile(r"\s+(?:Weichen Sie|Voraussichtliche Dauer|Grund:)")


# What a rider has to do, as WL's texts say it.
_RIDER_CONSEQUENCE_RE = re.compile(
    r"\b(?:Kein Betrieb|Betrieb (?:ab|nur|über|zwischen|bis)|Züge halten|Busse halten|hält|Umleitung|umgeleitet"
    r"|Ersatzbus|Shuttlebus|Einstieg|benützen|benutzen|ausweichen)\b",
    re.IGNORECASE,
)
# A negation says nothing a text in other words does not: "Kein Betrieb"
# beside "Derzeit ist ein Betrieb nicht möglich" (1A on 2026-09-22).
_NEGATIONS: frozenset[str] = frozenset({"kein", "keine", "keinen", "nicht"})


# A measure the display names as a noun and the long message as a participle
# is one measure: "Umleitung über Inzersdorfer Straße" under "Die Linie 66A
# wird … über Inzersdorfer Straße umgeleitet" read the detour twice
# (2026-11-06 05:30). The rule is the word formation, not a list: a noun in
# -ung and a participle share the verb's stem ("Umleit-ung" and
# "um-ge-leit-et", "Kurzführ-ung" and "kurz-ge-führ-t", "Verleg-ung" and
# "ver-leg-t"); a separable prefix stands in front of the "ge", an
# inseparable one has none. WL's tickers since September: Umleitung and
# umgeleitet, Kurzführung and kurzgeführt, Verlegung and verlegt, Auflassung
# and aufgelassen, Einstellung and eingestellt.
_NOUN_STEM_RE = re.compile(r"^(?P<stem>[a-zäöüß]{3,})ung(?:en)?$")
_PARTICIPLE_STEM_RE = re.compile(
    r"^(?P<prefix>ab|an|auf|aus|ein|kurz|um|weiter|wieder|zu|zurück)?ge(?P<stem>[a-zäöüß]{3,}?)(?:e?t|en)(?:e|en|er|es)?$"
)
_INSEPARABLE_STEM_RE = re.compile(r"^(?P<stem>(?:be|ent|er|ver|zer)[a-zäöüß]{3,}?)(?:e?t|en)(?:e|en|er|es)?$")
# An inflected form is at most this much longer: "Verspätungen" says
# "Verspätung", a compound is another word ("Betriebsschluss" does not say
# "Betrieb", and "Betrieb ab Neubaugasse, Burggasse" was dropped under it).
_INFLECTION_LETTERS = 3


def _word_stem(word: str) -> str | None:
    """The verb stem of a noun in -ung or of a participle, ``None`` for any other word (see above)."""
    noun = _NOUN_STEM_RE.match(word)
    if noun:
        return noun["stem"]
    participle = _PARTICIPLE_STEM_RE.match(word)
    if participle:
        return f"{participle['prefix'] or ''}{participle['stem']}"
    inseparable = _INSEPARABLE_STEM_RE.match(word)
    return inseparable["stem"] if inseparable else None


def _same_word(token: str, said: frozenset[str], stems: frozenset[str]) -> bool:
    """Whether *token* is among *said*: as written, inflected, or as the noun or participle of one verb."""
    if token in said:
        return True
    if len(token) >= 5 and any(
        len(word) >= 5
        and abs(len(word) - len(token)) <= _INFLECTION_LETTERS
        and (word.startswith(token) or token.startswith(word))
        for word in said
    ):
        return True
    stem = _word_stem(token)
    return stem is not None and stem in stems


def _said_already(message: str, said: frozenset[str]) -> bool:
    """Whether every word of *message* that carries meaning is among *said*.

    Words of up to three letters carry none here: "Betrieb ab
    Hofwiesengasse" adds nothing to "Betrieb nur zwischen Westbahnhof S U
    und Hofwiesengasse" (60 on 2026-09-22). An inflected form counts from
    five letters on ("Verspätung" is in "Verspätungen"), a compound does not
    (``_INFLECTION_LETTERS``), and a noun in -ung says its participle
    (``_word_stem``; 2026-11-06).
    """
    stems = frozenset(stem for stem in map(_word_stem, said) if stem)
    return all(
        _same_word(token, said, stems)
        for token in _message_tokens(message)
        if len(token) > 3 and token not in _NEGATIONS
    )


# A display's "Kein Betrieb zwischen Rathaus und Schottenring" is WL's own
# "Die Linie U2 fährt derzeit nicht zwischen Rathaus und Schottenring." once
# more. On 2026-12-28 the text said the closed section twice, and "Ersatz:
# Linien D, 1 und 71." fell behind the two sentences the feed shows; eleven
# closures of the U-Bahn since June came with both. Whichever end comes
# first, the section is the same. "Kein Betrieb ab Karlsplatz" stays beside
# "nicht zwischen Karlsplatz und Oper", it says another one. All 84 WL texts
# of a line that does not run have this wording.
_NO_SERVICE_RE = re.compile(r"^(?:derzeit\s+)?kein\s+Betrieb\s+(?=\w)", re.IGNORECASE)
_NOT_RUNNING_RE = re.compile(r"\b(?:fährt|fahren|verkehrt|verkehren)\b[^,;:]*\bnicht\s+(?=zwischen\b)", re.IGNORECASE)


def _closure_said(message: str, text: str) -> bool:
    """Whether *text* says "fährt … nicht zwischen" for the section *message* closes with "Kein Betrieb" (see above)."""
    closed = _NO_SERVICE_RE.match(message)
    if closed is None:
        return False
    section = {"zwischen" if word == "zw" else word for word in _message_tokens(message[closed.end():])}
    return any(
        section <= _message_tokens(sentence[closure.end():])
        for sentence in _SENTENCE_SPLIT_RE.split(text)
        if (closure := _NOT_RUNNING_RE.search(sentence))
    )


def _unsaid(candidates: Sequence[str], entry: FeedItem) -> list[str]:
    """What of *candidates*, texts of display tickers, neither the title nor the text of *entry* says.

    A bare "Fahrtbehinderung" adds nothing.
    """
    text = _ticker_text(entry)
    title = _rendered_title(entry)
    said = _message_tokens(f"{title} {text}")
    return [
        message for message in _distinct_messages(candidates, title)
        if message.casefold() != _HINDRANCE.casefold()
        and not _said_already(message, said)
        and not _closure_said(message, text)
    ]


def _announced(part: _TickerPart, cause: str) -> str:
    """What a ticker says beyond the incident of *cause*: its consequence, or all of it for that cause or none.

    A display that names the incident in another word ("Verkehrsunfall"
    beside "Grund: Polizeieinsatz", 12 on 2026-11-05) gives its consequence
    only: its word would read as a second cause (48A on 2026-09-27).
    """
    if part.cause and cause and _cause_key(part.cause) != _cause_key(cause):
        return part.consequence
    return part.consequence or part.body


def _with_consequences(entry: FeedItem, members: Sequence[FeedItem]) -> FeedItem:
    """*entry* with what *members* announce and its own text does not.

    A long message stands for its incident, within its window and beyond;
    without this it would drop the tickers of the same cause, or of none,
    with their stops. A bare "Fahrtbehinderung" adds nothing. Where its
    measure says what a rider has to do, the tickers join its sentence
    (60 on 2026-09-22: "Betrieb nur zwischen Westbahnhof S U und
    Hofwiesengasse; Züge halten bei der Linie 62 Fahrtrichtung Lainz.
    Weichen Sie …"). Where it does not, they come first (26E from
    2026-09-25: "Busse halten Satzingerweg 41, …; Ersatzbus hält
    Karl-Waldbrunner-Platz …" before "Die Kapazitäten der Ersatzlinie
    26E …"). What tells a rider nothing to do comes last.
    """
    text = _ticker_text(entry)
    cause = _ticker_part(entry).cause
    # The cause glued in front ("Gasrohrgebrechen Shuttlebus eingerichtet, …") says nothing.
    messages = _unsaid(
        [_without_cause(_announced(part, cause), cause.casefold()).strip() for part in map(_ticker_part, members)], entry
    )
    if not messages:
        return entry
    rider = [without_full_stop(m) for m in _shared_openings(messages) if _RIDER_CONSEQUENCE_RE.search(m)]
    rest = [without_full_stop(m) for m in messages if not _RIDER_CONSEQUENCE_RE.search(m)]
    tail = _LONG_MESSAGE_TAIL_RE.search(text)
    cut = tail.start() if tail else len(text)
    measure = text[:cut].rstrip()
    if rider and _RIDER_CONSEQUENCE_RE.search(measure):
        # In the measure's own sentence, before the advice, expected end and
        # cause: the summary keeps two sentences, and "Wipplingerstr 39." ends
        # none it can see (D on 2026-09-30).
        text = f"{without_full_stop(measure)}; {_as_sentence('; '.join(rider))}{text[cut:]}"
    elif rider:
        text = f"{_as_sentence('; '.join(rider))} {text}"
    if rest:
        # What tells a rider nothing to do ("Derzeit längere Wartezeiten!")
        # must not push the text's own cause or end out of the summary.
        text = _then_sentence(text, _as_sentence("; ".join(rest)))
    merged = cast(FeedItem, dict(entry))
    merged["description"] = text
    return merged


def _incident_entry(items: Sequence[FeedItem], groups: Sequence[list[int]]) -> tuple[int, FeedItem]:
    """The entry of one incident and the index it takes.

    A long message stands for its incident, as within its window; of
    several, the newest. What the groups without a long message announce
    beyond its text is kept (``_with_consequences``). Otherwise all
    messages of the incident are merged as one window would be.
    """
    telling = [group for group in groups if _telling_long_message([items[index] for index in group]) is not None]
    if not telling:
        members = sorted((index for group in groups for index in group), key=lambda i: _publication_key(items, i))
        if len(members) == 1:
            return members[0], items[members[0]]
        return members[0], _merged_ticker([items[index] for index in members])
    chosen = max(telling, key=lambda group: _publication_key(items, group[0]))
    entry = items[chosen[0]] if len(chosen) == 1 else _merged_ticker([items[index] for index in chosen])
    others = [items[index] for group in groups if group not in telling for index in group]
    return chosen[0], _with_consequences(entry, others) if others else entry


def _incident_start(entry: FeedItem) -> datetime:
    when = entry.get("starts_at") or entry.get("pubDate")
    return _to_utc(when) if isinstance(when, datetime) else datetime.min.replace(tzinfo=UTC)


def _listed_incident(entry: FeedItem) -> tuple[str, str]:
    """Label and detail of one incident in a combined entry.

    ``Demonstration`` and ``Betrieb nur zwischen St. Marx S und Landstraße S
    U; Betrieb ab Landstraße`` — the measure a long message opens with,
    without the advice, the expected end and the "Grund: …" the label
    already says (``_LONG_MESSAGE_TAIL_RE``), then the consequence the
    display names where it adds to that ("Busse halten bei der Linie 14A");
    a bare "Fahrtbehinderung" beside a measure adds nothing. "" when
    nothing is left.
    """
    part = _ticker_part(entry)
    label = part.cause or part.body
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(_LONG_MESSAGE_TAIL_RE.split(part.extra, maxsplit=1)[0])]
    reason = f"grund: {label.casefold()}"
    measure = without_full_stop(next((s for s in sentences if s and s.rstrip(" .").casefold() != reason), ""))
    consequence = without_full_stop(part.consequence.strip())
    if consequence and _WL_STOCK_SENTENCE_RE.match(f"{measure}."):
        measure = ""  # WL's stock sentence gives way to anything concrete
    details = [measure] if measure else []
    if consequence and not (
        measure and (consequence.casefold() == _HINDRANCE.casefold() or _message_tokens(consequence) <= _message_tokens(measure))
    ):
        details.append(consequence)
    return label, "; ".join(d for d in details if d.casefold() != label.casefold())


def _incident_sentences(listed: Sequence[tuple[str, str]]) -> list[str]:
    """One sentence per incident that says more than its label, within 180 characters.

    The summary keeps two sentences and 180 characters. An incident that
    only has its label (or WL's stock sentence beside something concrete)
    is named by the title and takes no sentence; over the budget, the
    longest detail gives up its last consequence first (62 on 2026-09-28:
    "ÖBB Bauarbeiten: Züge halten bei Linie 18, Richtung Burggasse; Kein
    Betrieb" beside "Oberleitungsgebrechen: …"). A label whose agent the
    title leaves out (:func:`_title_cause`) says it here, with or without
    a detail: "Beschädigte Oberleitung durch einen LKW."
    """
    concrete = any(detail and not _WL_STOCK_SENTENCE_RE.match(f"{detail}.") for _, detail in listed)
    said = [
        (label, detail if detail and not (concrete and _WL_STOCK_SENTENCE_RE.match(f"{detail}.")) else "")
        for label, detail in listed
    ]
    kept = [(label, detail.split("; ") if detail else []) for label, detail in said if detail or _title_cause(label) != label]
    if not kept:
        return [_as_sentence(label) for label, _ in listed]

    def sentence(label: str, parts: Sequence[str]) -> str:
        return _as_sentence(f"{label}: {'; '.join(parts)}" if parts else label)

    shared = {"; ".join(parts).casefold() for _, parts in kept if parts}
    if len(kept) > 1 and len(shared) == 1 and all(parts or _title_cause(label) != label for label, parts in kept):
        # Two incidents with one consequence say it once: "Fahrtbehinderung."
        # under "71: Polizeieinsatz, Rettungseinsatz" (2026-10-29), not once
        # per cause; an agent the title leaves out says it with it.
        agents = [label for label, _ in kept if _title_cause(label) != label]
        parts = next(parts for _, parts in kept if parts)
        return [sentence(" und ".join(agents), parts) if agents else _as_sentence("; ".join(parts))]

    while len(" ".join(sentence(label, parts) for label, parts in kept)) > 180:
        longest = max(kept, key=lambda entry: len("; ".join(entry[1])))
        if len(longest[1]) < 2:
            break
        longest[1].pop()
    return [sentence(label, parts) for label, parts in kept]


# Who caused it stands in the text, not in the title (operator decision
# 2026-11-02): "27: Stromstörung, Signalstörung, Beschädigte Oberleitung"
# over "Beschädigte Oberleitung durch einen LKW." (2026-10-27). WL's causes
# since July with such an agent: "Beschädigte Oberleitung durch einen LKW",
# "Fahrleitungsgebrechen durch LKW"; a place ("PKW im Gleis", "Störung an
# einem Bahnübergang") is part of the cause and stays.
_CAUSE_AGENT_RE = re.compile(r"^(?P<cause>[A-ZÄÖÜ].*?)\s+durch\s+\S.*$")


def _title_cause(label: str) -> str:
    """*label* as a combined title names it: without the agent behind "durch"."""
    match = _CAUSE_AGENT_RE.match(label)
    return match["cause"] if match else label


def _combined_incidents(entries: Sequence[FeedItem]) -> FeedItem:
    """One entry for different incidents of the same lines, newest first (see above)."""
    lead = entries[0]
    merged = cast(FeedItem, dict(lead))
    listed = [_listed_incident(entry) for entry in entries]
    merged["title"] = _ticker_prefix(_rendered_title(lead)) + ", ".join(_title_cause(label) for label, _ in listed)
    merged["description"] = " ".join(_incident_sentences(listed))
    ends = [e for e in (entry.get("ends_at") for entry in entries) if isinstance(e, datetime)]
    merged["ends_at"] = max(ends, key=_to_utc) if len(ends) == len(entries) else None
    merged["_wl_incidents"] = len(entries)
    return merged

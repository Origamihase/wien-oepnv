"""WL texts without the spaces between their parts: put them back before anything reads the text.

Since 23.11.2026 WL sends many disruption texts with their parts glued
together. Real texts from ``data/raw/wl/trafficInfoList.json``:

* ``Linie 44:Unregelmäßige Intervalle in Richtung Schottentor U.Line 44:Grund: Falschparker.``
  (I20261201-0045, 01.12.2026)
* ``Linie 37:Fahrtbehinderung in Richtung Schottentor U.Linie 38:Fahrtbehinderung …``
  (I20261202-0025, 02.12.2026)
* ``Linie 43:Fahrtbehinderung in Richtung Wattgasse, Betriebsbahnhof
  HernalsVoraussichtliche Dauer: 10:25 Uhr.Grund: Verkehrsunfall …``
  (I20261202-0030, 02.12.2026)

Every later step expects WL's earlier form ``Linie 44: Text. Grund: …``:
the line prefix (``_WL_DESC_LINIE_PREFIX_RE``), the split into the
segments of several lines (``_WL_DESC_LINE_SEGMENT_SPLIT_RE``) and the
sentence split all need the space. Without it the feed read
"Linie 37:Fahrtbehinderung in Richtung Schottentor.Linie 38:…" (KI-Wächter,
issues #2226 to #2241).

Between 26.11. and 01.12.2026 WL also put an English copy of a segment
into its German text, ``Linie U4: Unregelmäßige Intervalle in beiden
Richtungen. Line U4: Delays in both directions. Grund: …`` (24 texts), or
only the English label (``Line 44:Grund: Falschparker.``). The German feed
showed the English sentence. A segment that starts with ``Line <line>:``
leaves the text; a bare English label before ``Grund:`` leaves alone.

The repair puts back only what WL's own earlier texts have: a space after
the colon of a line prefix, a space after a full stop between two sentences,
a full stop and a space before ``Voraussichtliche Dauer:``, ``Grund:``,
``Ersatz:`` or ``Linie <line>:`` glued to the word before, a space after
the full stop behind a line number before WL's next part (``80A.Voraussichtliche``),
one full stop for two (``Richtungen.. Grund``), a space in ``ca.11:00`` and
``Uhr`` for ``uhr`` after a time. Words WL glued without any mark
("Richtungenzwischen", 1: Umleitung, 25.11.2026) cannot be told apart from
real words here; the fetch puts their space back from WL's HTML version of
the text, which has a line break there (``src/providers/wl_html_breaks.py``,
since 16.12.2026). A text in HTML (a WL
notice) gets only the last two, because a link can hold a full stop before
a capital letter.

WL also leaves the full stop out where the space is there ("… 13:45 Uhr
Grund dafür ist ein Polizeieinsatz.", 60A, 29.12.2026, KI-Wächter issue
#2285): :func:`close_wl_sentences` puts it back in the text of a message.
"""

from __future__ import annotations

import re

from .wl_measures import _WL_DESC_LINE_TOKEN

__all__ = ["close_wl_sentences", "repair_wl_spacing"]

_LINES = rf"(?:{_WL_DESC_LINE_TOKEN})(?:\s*[/+,]\s*(?:{_WL_DESC_LINE_TOKEN})){{0,20}}"

# "Linie 44:Unregelmäßige" -> "Linie 44: Unregelmäßige"; not "Linie 44: …"
# and not a time ("Linie 9 um 10:25").
_PREFIX_COLON_RE = re.compile(rf"\b(Linien?\s+{_LINES})\s*:(?=[^\s\d])")

# "… Hernals" + "Voraussichtliche Dauer:" glued: a lower-case letter right
# before one of WL's part labels.
_GLUED_LABEL_RE = re.compile(
    rf"(?<=[a-zäöüß])(?=(?:Voraussichtliche\s+Dauer|Grund|Ersatz)\s*:|Linien?\s+{_LINES}\s*:)"
)

# "Schottentor U.Linie 38:", "Uhr.Grund:", "beiden Richtungen.Grund:":
# a full stop after a word (or WL's "S"/"U" marker) and before a word
# that starts with a capital letter followed by a small one.
_GLUED_SENTENCE_RE = re.compile(r"(?:(?<=[a-zäöüß)])|(?<=\s[SU]))([.!?])(?=[A-ZÄÖÜ][a-zäöü])")

# "Unregelmäßige Intervalle in beiden Richtungen Grund: Rettungseinsatz."
# (I20261201-0034, 01.12.2026): a space, but no full stop before the label.
_UNMARKED_LABEL_RE = re.compile(r"(?<=[a-zäöüß])\s+(?=(?:Voraussichtliche\s+Dauer|Grund)\s*:)")

# The same slip in front of a whole sentence, or behind WL's "S"/"U" marker:
# "… nicht eingehalten werden Die Störung dauert voraussichtlich …" (U6,
# 22.09.2026), "… und Landstraße Weichen Sie ersatzweise …" (2/74A,
# 10.10.2026), "… Quartier Belvedere S Voraussichtliche Dauer: …" (11,
# 24.09.2026), "Voraussichtliche Dauer: 13:45 Uhr Grund dafür ist ein
# Polizeieinsatz." (60A, 29.12.2026). What opens a new part inside a line is
# one of WL's labels, "Grund dafür …", or a word German writes with a capital
# only at the start of a sentence: an article, a verb in front of "Sie". And
# the clock time of a "Dauer:" ends that part, whatever follows.
_PART_OPENER = (
    r"(?:Voraussichtliche\s+Dauer|(?<!oraussichtliche )Dauer|Grund|(?<!\b[Aa]ls )Ersatz)\s*:"
    r"|(?:Grund\s+dafür|Die|Der|Das|[A-ZÄÖÜ][a-zäöüß]+en\s+Sie)\s"
)
_UNMARKED_PART_RE = re.compile(rf"(?<=[\w)])[^\S\n]+(?={_PART_OPENER})")
_CLOSED_DURATION_RE = re.compile(
    r"(?<=Dauer: )((?:ca\.\s?)?[^.:\n]{0,30}\b\d{1,2}(?:[:.]\d{2})?\s+Uhr)[^\S\n]+(?=[A-ZÄÖÜ])"
)

# "Linien U1, 80A.Voraussichtliche Dauer:", "Linie U6.Voraussichtliche":
# after a line number or a station marker the full stop is found by the
# word WL starts its next part with.
_GLUED_PART_RE = re.compile(
    r"(?<=[A-Z0-9])([.!?])(?=(?:Voraussichtlich|Grund|Ersatz|Weiterfahrt|Derzeit|Die\s|Linien?\s))"
)

# "Richtungen.. Grund:" -> "Richtungen. Grund:" (not "…" or "...").
_DOUBLE_STOP_RE = re.compile(r"(?<!\.)\.\.(?!\.)")

# "ca.11:00" -> "ca. 11:00".
_CIRCA_DIGIT_RE = re.compile(r"\bca\.(?=\d)")

# "13:50 uhr." -> "13:50 Uhr."
_LOWER_UHR_RE = re.compile(r"(?<=\d)\s+uhr\b")

# An English segment: "Line U4: Delays in both directions." at the start of
# the text or of a sentence. Its end is the next full stop before a space or
# the end of the text.
_ENGLISH_LABEL_RE = re.compile(rf"(?:^|(?<=[.!?]\s))Line\s+{_LINES}\s*:\s*")
_SENTENCE_END_RE = re.compile(r"[.!?](?=\s|$)")
_GERMAN_PREFIX_RE = re.compile(rf"Linien?\s+{_LINES}\s*:")


def _drop_english_segments(text: str) -> str:
    """Remove WL's English ``Line X: …`` segments from a German text."""
    while True:
        match = _ENGLISH_LABEL_RE.search(text)
        if match is None:
            return text
        rest = text[match.end():]
        if rest.startswith("Grund"):
            # "Line 44:Grund: Falschparker." - only the label is English.
            text = text[: match.start()] + rest
            continue
        # The segment ends at its full stop or, where WL left that out
        # ("Line 11:Disruption towards …, ZinnergasseLinie 71:…"), where
        # the next German segment begins.
        end = _SENTENCE_END_RE.search(rest)
        stop = end.end() if end else len(rest)
        german = _GERMAN_PREFIX_RE.search(rest, 0, stop)
        tail = rest[german.start() if german else stop:].lstrip()
        text = (text[: match.start()] + tail).rstrip()


def repair_wl_spacing(text: str) -> str:
    """Put back the spaces WL leaves out between the parts of a text (see module doc)."""
    if not text:
        return text
    repaired = _LOWER_UHR_RE.sub(" Uhr", _CIRCA_DIGIT_RE.sub("ca. ", text))
    if "<" in repaired:
        return repaired
    # The glued label first: "ZinnergasseLinie 71:" has no word boundary
    # before "Linie" until the full stop is back.
    repaired = _GLUED_LABEL_RE.sub(". ", repaired)
    repaired = _UNMARKED_LABEL_RE.sub(". ", repaired)
    repaired = _PREFIX_COLON_RE.sub(r"\1: ", repaired)
    repaired = _GLUED_SENTENCE_RE.sub(r"\1 ", repaired)
    repaired = _GLUED_PART_RE.sub(r"\1 ", repaired)
    repaired = _DOUBLE_STOP_RE.sub(".", repaired)
    return _drop_english_segments(repaired)


def close_wl_sentences(text: str) -> str:
    """Put back the full stops WL leaves out between two parts of a text (``_PART_OPENER``).

    For the text of a message, not for its title: a display title "49:
    Schadhafter Zug Benützen Sie die Linie 52" is the two lines of its text
    in one, and stays comparable with them.
    """
    if not text or "<" in text:
        return text
    return _UNMARKED_PART_RE.sub(". ", _CLOSED_DURATION_RE.sub(r"\1. ", text))

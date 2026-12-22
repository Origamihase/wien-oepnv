"""A long WL notice says first what the rider cannot do (operator decision 03.12.2026).

WL writes a notice as cause first and consequence last. The 1A notice of
17.-23.11.2026 read::

    Am Montag, den 23.11.2026 wird in der Zeit zwischen ca. 10:00 Uhr bis
    ca. 11:00 Uhr die Strauchgasse und Herrengasse, in 1010 Wien wegen einer
    Übung am Pollersperrsystem polizeilich gesperrt. Ein Betrieb der Linie
    1A ist nicht möglich.

The first sentence alone is over 180 characters, so the feed showed "…
wegen einer Übung am Pollersperrsystem …" and never "Ein Betrieb der Linie
1A ist nicht möglich." (KI-Wächter, issues #2219 to #2225). Operator
decision 03.12.2026, "Ja, Folge-Satz zuerst": when the sentence with the
consequence would be cut off behind the sentences before it, it moves to
the front, as ÖBB's "keine Fahrten möglich" does since 13.11.2026, and the
sentences before it follow, cut at the word as before. WL's words stay as
they are, only their order changes; a notice whose consequence fits
keeps WL's order.

Whether the consequence fits is read from the summary the feed makes of
the sentences in WL's order (:func:`_shown_in_order`), not counted apart
from it (code audit 2026-12-22): the feed shows the first sentence, the
second only when it may follow, and cuts at 180 characters. Counted apart,
a consequence in the third sentence of a short notice ("Am Montag wird die
Herrengasse gesperrt. Grund ist eine Übung der Polizei. Ein Betrieb der
Linie 1A ist nicht möglich.") and one early in a second sentence that runs
on past 180 characters looked shown, and the feed dropped both.
"""

from __future__ import annotations

import re

from .oebb_lead import _with_second_sentence
from .summary_text import _truncate_summary_180

__all__ = ["_wl_consequence_first"]

# What does not run, as WL's notices say it. Only such a sentence moves:
# a detour or a replacement bus is told by the measures WL lists anyway.
_CONSEQUENCE_RE = re.compile(
    r"\b(?:nicht\s+möglich|kein(?:en)?\s+Betrieb|eingestellt|nicht\s+angefahren"
    r"|(?:fährt|fahren|hält|halten)\s+(?:\S+\s+){0,3}nicht\b)",
    re.IGNORECASE,
)
# A sentence in front that already says what changes for the rider keeps
# WL's order: "… kommt es zu Einschränkungen bei der Linie 1. Maßnahmen:
# Linie 1: Betrieb nur zwischen …", "… kommt es zu Linien- und
# Intervallanpassungen im Netz."
_ALREADY_SAID_RE = re.compile(
    r"\b(?:Betrieb|\w*einschränkung\w*|\w*anpassung\w*|Umleitung\w*|umgeleitet|kurzgeführt|geführt|Ersatz\w*"
    r"|Maßnahmen|Intervall\w*|hält|halten|Haltestelle\w*)\b|nicht\s+möglich",
    re.IGNORECASE,
)


def _shown_in_order(sentences: list[str], raw_title: str) -> str:
    """The summary the feed makes of a WL notice's *sentences* in their order.

    The first sentence, the second when it may follow
    (:func:`_with_second_sentence`), cut at 180 characters
    (:func:`_truncate_summary_180`), as ``item_format`` builds it.
    """
    shown = sentences[0]
    if len(sentences) > 1:
        shown = _with_second_sentence(shown, sentences[1], oebb=False, raw_title=raw_title)
    return _truncate_summary_180(shown)


def _wl_consequence_first(sentences: list[str], *, notice: bool, raw_title: str = "") -> list[str]:
    """*sentences* of a WL notice with its consequence in front when the feed would not show it (see module doc)."""
    if not notice or len(sentences) < 2:
        return sentences
    for index, sentence in enumerate(sentences[1:], start=1):
        if _ALREADY_SAID_RE.search(sentences[index - 1]):
            return sentences
        match = _CONSEQUENCE_RE.search(sentence)
        if match:
            # Shown where it stands: the summary keeps its words.
            if sentence[: match.end()] in _shown_in_order(sentences, raw_title):
                return sentences
            # One sentence for the extract downstream, so the sentences it
            # moved past are cut at the word, not dropped: on the day of the
            # 1A exercise "zwischen ca. 10:00 Uhr bis ca. 11:00 Uhr" is the
            # only place the hours stand.
            return [" ".join([sentence, *sentences[:index]]), *sentences[index + 1 :]]
    return sentences

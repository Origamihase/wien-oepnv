"""WL's "Linie 25 in Tokiostraße benützen", written as WL's stock referral.

WL tells riders to take another line with a bare infinitive at the start of
a clause: "Linie 25 in Tokiostraße benützen; Züge halten bei der Haltestelle
der Linie 31." (27: Stromstörung, 02.12.2026). The model has no subject for
the infinitive and read it two ways, both published or reproduced on the
same text: "Use 25 line in Tokiostraße; trains stop …" and "Use line 25 in
Tokiostraße; use trains stop at the stop of line 31." Written as the stock
referral "Weichen Sie ersatzweise auf die Linie …" (``_USE_LINE_INSTEAD_RE``
does the same for "10A ausweichen"), the glossary renders the verb and the
line word ("alternatively use line 25 in Tokiostraße"), and the model only
sees the place.

Vehicles that name their lines before the verb, "Züge der Linien 5 und 12
Halten bei den Linien 43 und 44" (WL board, 26.11.2026, the verb in capitals),
kept the glossary's "Züge halten" ("trains stop") apart, and the model read
"Hold on lines 43 and 44" or "hold at the stops of lines 43 and 44". The lines
go in front as a label, "Linien 5 und 12: Züge halten …", the form WL's own
tickers use. "… halten nicht in der Station" keeps its subject: "the trains
of line U2 do not stop at" was already right. EN only; the German feed keeps WL's words.
"""

from __future__ import annotations

import re

__all__ = ["_use_line_as_referral", "_vehicle_lines_first"]

_LINE = r"(?:U[1-6]|N?\d{1,3}[A-Z]?|[A-Z])"
# At a clause start only: "Bitte Linie 2 benützen" has a subject the model
# reads. The place between line and verb stays inside the clause.
_USE_LINE_RE: re.Pattern[str] = re.compile(
    r"(?:(?<=^)|(?<=[.;:,] )|(?<= - )|(?<= – ))Linie(n?) "
    rf"({_LINE}(?:(?:, | und | bzw\. | oder ){_LINE})*)"
    r"((?: [^.;:,!?]{1,60}?)?) ben[uü]tzen\b"
)


def _use_line_as_referral(text: str) -> str:
    """Rewrite "Linie X … benützen" into "Weichen Sie ersatzweise auf die Linie X …"."""
    return _USE_LINE_RE.sub(
        lambda m: f"Weichen Sie ersatzweise auf die Linie{m.group(1)} {m.group(2)}{m.group(3)}",
        text,
    )


_VEHICLE_LINES_RE: re.Pattern[str] = re.compile(
    rf"\b(Züge|Busse|Ersatzbusse) der (Linien?) ({_LINE}(?:(?:, | und ){_LINE})*) (?i:halten)\b(?! nicht)"
)


def _vehicle_lines_first(text: str) -> str:
    """Rewrite "Züge der Linien 5 und 12 Halten" into "Linien 5 und 12: Züge halten"."""
    return _VEHICLE_LINES_RE.sub(lambda m: f"{m.group(2)} {m.group(3)}: {m.group(1)} halten", text)

"""WL's "Bahnhof X" for a station of its directory: the feed names it as WL's timetable does, "X".

The English feed read "11A Station Heiligenstadt – Sturgasse" (05.12.2026)
and "between Station Heiligenstadt and Sievering" (26.11.2026): WL writes
"Bahnhof Heiligenstadt", the masking shields "Heiligenstadt", and the
model translated the word in front (KI-Wächter, issue #2255). WL's stop
directory (``data/wienerlinien-ogd-haltestellen.csv``) lists the stop as
"Bhf. Heiligenstadt", its timetable (``data/wienerlinien-gtfs-stops.csv``)
as "Heiligenstadt". Operator decision 2026-12-08: names are not translated,
and the feed uses the name of the timetable ("Heiligenstadt") in both feeds.

A station counts when the directory lists it as "Bhf. X" and the timetable
knows "X"; its "Bahnhof X", "Bhf. X" or "Bhf X" in a WL text becomes "X"
("Bahnhof Meidling S U, Schedifkaplatz" → "Meidling S U, Schedifkaplatz";
the S/U marker goes as for every stop, ``wl_stop_markers``). WL's depots
("Bahnhof Hernals", "Bahnhof Rudolfsheim") are no "Bhf." of the directory
and stay as WL wrote them, as do street names ("Bahnhofstraße").
"""

from __future__ import annotations

import csv
import io
import logging
import re
from functools import lru_cache
from pathlib import Path

from ..utils.files import read_capped_text
from ..utils.wl_stop_markers import MAX_WL_STOP_LIST_FILE_BYTES

__all__ = ["plain_station_names", "station_name_forms"]

logger = logging.getLogger(__name__)

_DATA = Path(__file__).resolve().parents[2] / "data"
_DIRECTORY = _DATA / "wienerlinien-ogd-haltestellen.csv"
_TIMETABLE = _DATA / "wienerlinien-gtfs-stops.csv"
_BHF_RE = re.compile(r"^Bhf\.?\s+(?P<name>[^,]+?)\s*(?:,|$)")


def station_name_forms(directory: list[str], timetable: set[str]) -> frozenset[str]:
    """The names X that *directory* lists as "Bhf. X" and *timetable* knows as "X"."""
    names: set[str] = set()
    for entry in directory:
        match = _BHF_RE.match(entry.strip())
        if match and match["name"] in timetable:
            names.add(match["name"])
    return frozenset(names)


def _read_column(path: Path, column: str, delimiter: str) -> list[str]:
    """The *column* of the CSV file *path*, read with the size cap of the WL stop lists."""
    text = read_capped_text(
        path, MAX_WL_STOP_LIST_FILE_BYTES, encoding="utf-8-sig", label=f"WL {path.stem}", logger=logger
    )
    if text is None:
        return []
    return [str(row.get(column) or "") for row in csv.DictReader(io.StringIO(text), delimiter=delimiter)]


_HTML_LETTERS = {"ä": "&auml;", "ö": "&ouml;", "ü": "&uuml;", "Ä": "&Auml;", "Ö": "&Ouml;", "Ü": "&Uuml;", "ß": "&szlig;"}


def _as_html(name: str) -> str:
    """*name* with its umlauts and ß as HTML entities ("H&uuml;tteldorf")."""
    return "".join(_HTML_LETTERS.get(char, char) for char in name)


@lru_cache(maxsize=1)
def _pattern() -> re.Pattern[str] | None:
    names = station_name_forms(
        _read_column(_DIRECTORY, "PlatformText", ";"), set(_read_column(_TIMETABLE, "stop_name", ","))
    )
    if not names:
        return None
    # WL's notices are HTML and write "H&uuml;tteldorf"; both spellings count.
    spellings = {form for name in names for form in (name, _as_html(name))}
    alternatives = "|".join(map(re.escape, sorted(spellings, key=len, reverse=True)))
    return re.compile(rf"(?<![\w-])(?:Bahnhof|Bhf\.?)(?:\s|&nbsp;)+(?P<name>{alternatives})(?![\w-])")


def plain_station_names(text: str) -> str:
    """*text* with WL's "Bahnhof X" of a directory station written "X" (see module doc)."""
    if not text:
        return text
    pattern = _pattern()
    if pattern is None:
        return text
    return pattern.sub(lambda match: match["name"], text)

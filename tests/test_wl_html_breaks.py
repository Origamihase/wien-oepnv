"""WL's plain text glues two HTML lines together; the HTML says where (KI-Wächter, issue #2262).

WL sends a long disruption as plain text (``description``) and as HTML
(``descriptionHTML``). A ``<br>`` leaves nothing in the plain text, so
"Prater Hauptallee<br>zwischen" became "Prater Hauptalleezwischen" in the
feed (I20261214-0036, 14.12.2026).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from types import TracebackType
from typing import Any, Literal
from zoneinfo import ZoneInfo

import pytest

from src.providers.wl_html_breaks import plain_description

VIENNA = ZoneInfo("Europe/Vienna")

# I20261214-0036 as WL sent it on 14.12.2026 (data/raw/wl/trafficInfoList.json).
_PLAIN_1436 = (
    "Linie 1:Umleitung in Richtung Prater Hauptalleezwischen Karlsplatz U und Julius-Raab-Platz über "
    "Schwarzenbergplatz und Stubentor U.Linie D:Umleitung in Richtung Nußdorfzwischen Schwarzenbergplatz "
    "und Börseüber Stubentor U und Schwedenplatz U.Linie 71:Betrieb nur zwischen Kaiserebersdorf und "
    "Schwarzenbergplatz.Ersatz: U-Bahnlinien.Voraussichtliche Dauer: 18:30 Uhr.Grund: Rettungseinsatz im "
    "Haltestellenbereich Rathausplatz, Burgtheater."
)
_HTML_1436 = (
    "<p><strong>Linie 1:</strong><br>Umleitung in Richtung Prater Hauptallee<br>zwischen Karlsplatz U und "
    "Julius-Raab-Platz <br>über Schwarzenbergplatz und Stubentor U.<br>Linie D:<br>Umleitung in Richtung "
    "Nußdorf<br>zwischen Schwarzenbergplatz und Börse<br>über Stubentor U und Schwedenplatz U.<br>"
    "<strong>Linie 71:</strong><br>Betrieb nur zwischen Kaiserebersdorf und Schwarzenbergplatz.</p>"
    "<p>Ersatz:  U-Bahnlinien.</p><p>Voraussichtliche Dauer: 18:30 Uhr.</p><p>Grund: Rettungseinsatz im "
    "Haltestellenbereich Rathausplatz, Burgtheater.</p>"
)


def test_the_html_lines_give_back_the_word_boundaries() -> None:
    text = plain_description({"description": _PLAIN_1436, "descriptionHTML": _HTML_1436})
    assert "Prater Hauptallee zwischen Karlsplatz U" in text
    assert "Richtung Nußdorf zwischen Schwarzenbergplatz und Börse über Stubentor U" in text
    # A line break behind a full stop or a colon is a boundary too.
    assert text.startswith("Linie 1: Umleitung")
    assert "Stubentor U. Linie D: Umleitung" in text
    assert "Ersatz: U-Bahnlinien. Voraussichtliche Dauer: 18:30 Uhr. Grund: Rettungseinsatz" in text
    # Only spaces were added.
    assert text.replace(" ", "") == _PLAIN_1436.replace(" ", "")


@pytest.mark.parametrize(
    ("plain", "description_html", "expected"),
    [
        # Already a space at the line break: nothing to add.
        ("Julius-Raab-Platz über Börse", "Julius-Raab-Platz <br>über Börse", "Julius-Raab-Platz über Börse"),
        # A hyphen or slash at the end of a line continues the same word.
        ("Julius-Raab-Platz", "Julius-<br>Raab-Platz", "Julius-Raab-Platz"),
        ("Linien 1/2", "Linien 1/<br>2", "Linien 1/2"),
        # A line that starts with a mark stays glued to the one before.
        ("Richtungen. Grund", "Richtungen<br>. Grund", "Richtungen. Grund"),
        # Entities and inline tags are part of the line.
        ("Zollamtsstraße zwischen", "<b>Zollamtsstra&szlig;e</b><br>zwischen", "Zollamtsstraße zwischen"),
    ],
)
def test_where_no_space_goes(plain: str, description_html: str, expected: str) -> None:
    assert plain_description({"description": plain, "descriptionHTML": description_html}) == expected


@pytest.mark.parametrize(
    "info",
    [
        # Ticker without HTML.
        {"description": "Demonstration\nEinstieg Schottenring 19"},
        {"description": "Gleisschaden", "descriptionHTML": None},
        {"description": "Gleisschaden", "descriptionHTML": "Gleisschaden"},
        # HTML with other wording (I20261031-0038: "Linie D" against "Linien D").
        {
            "description": "Die Linie U4 fährt derzeit nur zwischen Hütteldorf und Spittelau.Ersatz: Linie D.",
            "descriptionHTML": "<p>Die Linie U4 fährt derzeit nur zwischen Hütteldorf und Spittelau.</p>"
            "<p>Ersatz: Linien D.</p>",
        },
        # HTML that ends before the plain text does.
        {"description": "Umleitungzwischen A und B", "descriptionHTML": "Umleitung<br>zwischen A"},
    ],
)
def test_the_plain_text_stays_without_matching_html(info: dict[str, Any]) -> None:
    assert plain_description(info) == str(info["description"]).strip()


class _Session:
    headers: dict[str, str] = {}

    def __enter__(self) -> _Session:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:
        return False


def test_the_fetch_reads_the_repaired_text(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.providers import wl_fetch

    now = datetime.now(VIENNA).replace(microsecond=0)
    info = {
        "name": "I20261214-0036",
        "title": "1, D, 71: Rettungseinsatz",
        "description": _PLAIN_1436,
        "descriptionHTML": _HTML_1436,
        "relatedLines": ["1", "D", "71"],
        "refTrafficInfoCategoryId": 2,
        "time": {"start": (now - timedelta(minutes=10)).isoformat(), "end": (now + timedelta(hours=1)).isoformat()},
    }
    monkeypatch.setattr(wl_fetch, "_fetch_traffic_infos", lambda *a, **kw: [info])
    monkeypatch.setattr(wl_fetch, "_fetch_news", lambda *a, **kw: [])
    monkeypatch.setattr(wl_fetch, "session_with_retries", lambda *a, **kw: _Session())
    (event,) = wl_fetch.fetch_events()
    assert "Prater Hauptallee zwischen" in event["description"]
    assert "Hauptalleezwischen" not in event["description"]

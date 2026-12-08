"""WL stops the export gives no point (``0000000000``) carry none.

The WL export of 6 December 2026 wrote ``0000000000`` for 152 haltepunkte
(among them "Bahnhof Heiligenstadt S U", "Stephansplatz U"); the station
directory took them as 0°/0°, which the schema rejects. Such a stop has
no coordinate; a stop without any haltepunkt point and without a GTFS
point takes the stop directory's own point.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.providers import oebb_route_title
from src.utils.stations_data import StationInfo
from src.wl_stations.entries import build_wl_entries
from src.wl_stations.ogd_csv import load_haltepunkte, load_haltestellen

_HALTESTELLEN = (
    "DIVA;PlatformText;Municipality;MunicipalityID;Longitude;Latitude\n"
    "60200265;Eibischweg;Wien;49000001;16.4765845;48.2446391\n"
    "60200491;Bhf. Heiligenstadt;Wien;49000001;0000000000;0000000000\n"
)
_HALTEPUNKTE = (
    "StopID;DIVA;StopText;Municipality;MunicipalityID;Longitude;Latitude\n"
    "4001;60200265;Eibischweg;Wien;49000001;0000000000;0000000000\n"
    "4002;60200491;Bahnhof Heiligenstadt S U;Wien;49000001;0000000000;0000000000\n"
    "4003;60200491;Bahnhof Heiligenstadt S U;Wien;49000001;16.3655;48.2490\n"
)


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_a_zero_point_is_no_point(tmp_path: Path) -> None:
    stops = load_haltepunkte(_write(tmp_path, "hp.csv", _HALTEPUNKTE))
    assert [(s.stop_id, s.latitude, s.longitude) for s in stops] == [
        ("4001", None, None),
        ("4002", None, None),
        ("4003", 48.2490, 16.3655),
    ]
    stations = load_haltestellen(_write(tmp_path, "hs.csv", _HALTESTELLEN))
    assert (stations["60200491"].latitude, stations["60200491"].longitude) == (None, None)
    assert stations["60200265"].latitude == pytest.approx(48.2446391)


def test_the_entries_carry_no_zero_and_fall_back_to_the_directory(tmp_path: Path) -> None:
    stations = load_haltestellen(_write(tmp_path, "hs.csv", _HALTESTELLEN))
    stops = load_haltepunkte(_write(tmp_path, "hp.csv", _HALTEPUNKTE))
    entries = {str(e["wl_diva"]): e for e in build_wl_entries(stations, stops)}
    heiligenstadt = entries["60200491"]
    # The one real haltepunkt gives the station point; the 0/0 one is null.
    assert (heiligenstadt["latitude"], heiligenstadt["longitude"]) == (48.249, 16.3655)
    for stop in heiligenstadt["wl_stops"]:  # type: ignore[attr-defined]
        assert stop.get("latitude") != 0.0
    # No haltepunkt point and no timetable point: the directory's own point.
    eibischweg = entries["60200265"]
    assert (eibischweg["latitude"], eibischweg["longitude"]) == (48.244639, 16.476585)


def _info(name: str, lat: float, lon: float) -> StationInfo:
    return StationInfo(name=name, in_vienna=True, pendler=False, latitude=lat, longitude=lon)


def test_two_routes_inside_each_other_keep_the_longer(monkeypatch: pytest.MonkeyPatch) -> None:
    # Wien Meidling and Wien Hauptbahnhof each lie in the corridor of the
    # other's stretch to Gramatneusiedl (directory of 6 December 2026):
    # both routes are part of each other, one must stay.
    monkeypatch.setattr(oebb_route_title, "_lies_on_route", lambda *_: True)
    infos: dict[str, StationInfo | None] = {
        "Wien Meidling": _info("Wien Meidling", 48.1745, 16.333796),
        "Wien Hauptbahnhof": _info("Wien Hauptbahnhof", 48.186124, 16.374106),
        "Gramatneusiedl": _info("Gramatneusiedl", 48.034917, 16.491315),
    }
    pairs = [("Wien Hauptbahnhof", "Gramatneusiedl"), ("Wien Meidling", "Gramatneusiedl")]
    assert oebb_route_title._drop_contained_routes(pairs, infos) == [
        ("Wien Meidling", "Gramatneusiedl")
    ]
    # Without points the first listed route stays.
    blind: dict[str, StationInfo | None] = {}
    assert oebb_route_title._drop_contained_routes(pairs, blind) == [pairs[0]]

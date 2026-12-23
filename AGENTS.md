# Informationen für KI-Agenten (AGENTS.md)

Dieses Dokument dient als Leitfaden für KI-Agenten, die an diesem Repository arbeiten. Es fasst die wichtigsten Architektur-Entscheidungen, Werkzeuge und Sicherheitsrichtlinien zusammen.

## Projektüberblick

Das Projekt `wien-oepnv` aggregiert Verkehrsmeldungen (Wiener Linien, ÖBB, Stadt-Wien-Baustellen plus den VOR/VAO-basierten S-Bahn-Stammstrecken-Monitor) und stellt sie als RSS-Feed sowie JSON-Daten bereit. Es legt höchsten Wert auf **Reproduzierbarkeit**, **Sicherheit** und **Datenintegrität**.

> **Hinweis zum VOR-Scope:** Seit der Konsolidierung vom 2026-05-11 ist VOR **kein eigenständiger Disruption-Provider** mehr (das frühere `fetch_events` des VOR-Providers wurde entfernt). Die VOR/VAO ReST API wird ausschließlich vom Stammstrecken-Verspätungs- und Ausfall-Monitor (`scripts/update_stammstrecke_hbf.py`) konsumiert. Wer einen neuen VOR-Konsumenten plant, muss zwei Quota-Schichten beachten: (a) das Workflow-Pre-Flight-Gate `scripts/preflight_quota_check.py` (verhindert Cron-Ticks, sobald der persistierte Counter das Tagesbudget reißen würde), und (b) die per-Call-Funktion `_charge_one_request` in `src/stammstrecke/vao_trip.py` (über `scripts/update_stammstrecke_status.py` weiter importierbar; reserviert einen Quota-Slot **vor** jedem Network Call). Tagesbudget: 100 Requests, aktuell 48 davon vom Hbf-Monitor belegt — Details in `docs/architecture.md` §7.

### Priorität der Ausgaben

Das Projekt erzeugt mehrere Artefakte. Sie sind **nicht gleichwertig**:

| Rang | Ausgabe | Rolle |
| --- | --- | --- |
| **1** | `docs/feed.xml` — **der deutsche RSS-Feed** | Das Produkt. https://origamihase.github.io/wien-oepnv/feed.xml |
| 2 | `docs/feed.en.xml` | Englische Übersetzung des Feeds |
| 3 | `docs/statistik.md`, README-Block, Website-Dashboard | Auswertung und Darstellung |
| 4 | Logs, Validierungs-Reports, Heartbeats | Betrieb und Diagnose |

**Der deutsche Feed hat Vorrang vor allem anderen.** Ein Fehler, der ihn
betrifft, wird vor jedem Fehler bearbeitet, der ihn nicht betrifft — unabhängig
davon, welcher technisch interessanter ist. Ein Befund, der ausschließlich die
englische Übersetzung, die Statistik oder die Logs betrifft, ist wertvoll und
soll dokumentiert werden, wandert in der Reihenfolge aber nach hinten.

#### Warum: der Feed läuft auf Info-Displays

Der deutsche Feed wird unter anderem über **EasySignage auf Full-HD-Fernsehern**
ausgespielt. Daraus folgen Eigenschaften, die ein Feed-Reader am Schreibtisch
nicht hat und die bei jeder Änderung am Feed-Inhalt mitzudenken sind:

- **Die Item-Zahl ist hart begrenzt** (`MaxItems`, aktuell 10). Ein doppelter
  Eintrag ist kein Schönheitsfehler, sondern **verdrängt eine andere Störung
  vollständig** — sie erscheint gar nicht.
- **Gelesen wird aus Entfernung, ohne Interaktion.** Der Titel muss für sich
  allein stehen: kein Aufklappen, kein Nachschlagen in der Beschreibung, kein
  Zurückscrollen. Abgeschnittene, verstümmelte oder mehrfach identische Titel
  wirken hier stärker als in einer Liste am Bildschirm.
- **Die Anzeige rotiert.** Jedes Item kostet Bildschirmzeit; redundante Items
  kosten sie doppelt.

Konkret heißt das für die Bewertung eines Befunds — in dieser Reihenfolge:

1. **Verdrängt er Meldungen aus dem deutschen Feed?** (Duplikate, fälschlich
   verworfene Items, Dedupe-Fehler) — höchste Priorität.
2. **Verfälscht oder verstümmelt er, was im deutschen Feed steht?**
   (Titel-Kosmetik, Wort-Verklebungen, Abbrüche) — hohe Priorität.
3. **Betrifft er nur EN, Statistik, Dashboard?** — dokumentieren, nachrangig.
4. **Betrifft er nur Logs, Reports oder Laufzeitkosten?** — dokumentieren,
   zuletzt.

Sicherheits- und Datenintegritätsfragen stehen außerhalb dieser Rangfolge und
behalten ihren eigenen Vorrang.

### Wichtige Verzeichnisse
- `src/`: Der gesamte Quellcode des Pakets.
  - `src/build_feed.py`: Einstieg der Feed-Generierung (`main`, `lint`, die Feed-Kette `_assemble_feed_items`) und Fassade; der übrige Code steht in Teilen unter `src/feed_build/` (Liste in `docs/modularisierung.md`).
  - `src/providers/`: Adapter für die verschiedenen Datenquellen.
  - `src/utils/`: Hilfsmodule (HTTP, Caching, Environment, Textverarbeitung).
- `scripts/`: Wartungsskripte (Cache-Updates, Stations-Validierung). Viele werden über die CLI gekapselt.
- `tests/`: Umfangreiche Pytest-Suite.
- `docs/`: Dokumentation, Audit-Logs und Referenzen.
- `data/`: Stationsverzeichnis (`stations.json`) und Mapping-Dateien.

## Entwicklungsumgebung & Werkzeuge

### Unified CLI
Das Projekt nutzt einen zentralen Einstiegspunkt für fast alle Aufgaben:
```bash
python -m src.cli [command]
```
Wichtige Befehle:
- `python -m src.cli feed build`: Erzeugt den Feed lokal.
- `python -m src.cli checks`: Führt `ruff` (Linter), `mypy` (Type-Checker), `bandit`, den Secret-Scanner, das C901-Komplexitäts-Gate, das i18n-Gate des Dashboards und `pip-audit` aus (`scripts/run_static_checks.py`).
- `python -m pytest`: Führt die Test-Suite aus (kein eigenes `cli tests`-Subkommando).

### Testing
- Framework: `pytest`
- Ausführung: `pytest` (im Root-Verzeichnis); parallel wie in der CI: `python -m pytest -n auto`.
- Tests öffnen keine Netzverbindung: `_no_network` in `tests/conftest.py` lässt jeden Test scheitern, der sich mit etwas anderem als Loopback oder einem Unix-Socket verbindet. Die HTTP-Schicht wird gemockt (`responses`, `patch.object`); wer in `main()` eine neue Prüfung mit Netzabruf ergänzt, stubbt sie auch in den Tests, die `main()` ausführen.
- **Regel:** Vor jedem Commit müssen alle Tests bestehen. Neue Features oder Bugfixes müssen durch Tests abgedeckt sein.
- Tests, die `main()` ausführen, leiten `OUT_PATH`, `STATE_FILE` und die beiden `FEED_HEALTH*`-Pfade nach `tmp_path` um und patchen am Modulobjekt (`monkeypatch.setattr(bf.feed_config, …)`) statt über den String-Pfad `"src.build_feed.…"`. Autouse-Fixtures in `tests/conftest.py` wachen darüber (`docs/development-teil-4.md`, „Test-Isolation“).

### Statische Analyse
- **Ruff**: Für Linting und Code-Formatierung.
- **Mypy**: Für statische Typprüfung.
- Befehl: `python -m src.cli checks` (oder `scripts/run_static_checks.py`).

## Coding-Conventions & Sicherheit

1.  **Secrets & Konfiguration**:
    - **Niemals** Secrets (API-Keys, Token) im Code hardcoden.
    - Nutze `src.utils.env` oder `os.getenv`.
    - Secrets werden über Umgebungsvariablen oder `.env`-Dateien (nicht eingecheckt!) geladen.

2.  **Dateisystem & Pfade**:
    - Verwende **immer** `validate_path` oder `resolve_env_path` aus `src.feed.config`, wenn Dateipfade aus Konfigurationen verarbeitet werden. (`src.build_feed` re-exportiert nur `validate_path` als Test-Hook; `resolve_env_path` stammt aus `src.feed.config` und wird vom Paket `src.feed` re-exportiert, ist aber **nicht** aus `src.build_feed` importierbar.)
    - Schreiben ist nur in `docs/`, `data/` und `log/` erlaubt (Path-Traversal-Schutz; siehe `ALLOWED_ROOTS` in `src/feed/config.py`).
    - Verwende `src.utils.files.atomic_write` für alle Dateischreibvorgänge, um Atomizität und korrekte Berechtigungen sicherzustellen.
    - Tests, die temporäre Dateien benötigen, sollten diese in `data/` erstellen, um Path-Traversal-Checks zu bestehen.

3.  **Netzwerkzugriffe (SSRF-Schutz)**:
    - Verwende für externe Requests **ausschließlich** `src.utils.http.session_with_retries` und `fetch_content_safe`.
    - `fetch_content_safe` implementiert DNS-Rebinding-Schutz (Überprüfung der verbundenen IP) und Limits für die Antwortgröße (DoS-Schutz).
    - `validate_http_url` muss vor Redirects oder Request-Initiierung aufgerufen werden.

4.  **Logging**:
    - Sensible Daten (Token, Auth-Header) müssen vor dem Logging maskiert werden (siehe `_sanitize_message` in Providern).

5.  **Typisierung**:
    - Python 3.11+ Syntax.
    - Type-Hints sind **verpflichtend** (`from __future__ import annotations`).

6.  **Dateigröße (700 Zeilen, teilen statt kürzen)**:
    - Keine Textdatei hat mehr als 700 Zeilen (`tests/test_file_line_limit.py`). Ausgenommen sind nur Quelldaten (`data/`, `cache/`) und seit 2026-12-23 die Lock-Dateien, die pip-compile schreibt (`requirements.txt`, `requirements-dev.txt`, `requirements-bandit.txt`); ihre Quellen `requirements*.in` zählen.
    - Eine Datei mit 690 oder mehr Zeilen wird von der nächsten Änderung, die ihr eine Zeile hinzufügt, **nach Themen geteilt** (danach hat sie höchstens 550 Zeilen, neue Dateien höchstens rund 450, wörtlich verschoben, alter Pfad bleibt Fassade; `docs/modularisierung.md`, Nachtrag vom 2026-11-13).
    - **Niemals** Kommentare kürzen, Zeilen zusammenziehen oder Leerzeilen streichen, um unter der Grenze zu bleiben, auch nicht in zwei Schritten (erst kürzen, dann auffüllen). `python scripts/check_line_limit_edits.py` prüft das vor dem Commit und in der CI (Betreiberentscheidung 2026-11-13).

## Dokumentation
- Änderungen am Code müssen in der Dokumentation (z. B. `README.md` oder `docs/`) reflektiert werden, falls sich das Verhalten ändert.
- Halte Docstrings aktuell.

# Mitwirken am Wien ÖPNV Feed (CONTRIBUTING.md)

Danke für dein Interesse am Projekt! Wir freuen uns über Bug Reports, Feature Requests, Dokumentationsverbesserungen und Pull Requests.

## Entwicklungsumgebung aufsetzen

Das Projekt benötigt **Python 3.11+**.

1. **Repository klonen:**
   ```bash
   git clone https://github.com/origamihase/wien-oepnv.git
   cd wien-oepnv
   ```

2. **Virtuelles Environment erstellen und aktivieren:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   # Windows: .venv\Scripts\activate
   ```

3. **Abhängigkeiten installieren:**
   ```bash
   python -m pip install "pip<27"
   python -m pip install --require-hashes -r requirements.txt
   python -m pip install --require-hashes -r requirements-dev.txt
   ```
   Beides sind Lock-Dateien mit festen Versionen und Prüfsummen für Linux
   x86_64 mit Python 3.11, wie in der CI. Eine neue Abhängigkeit kommt in
   `requirements.in` oder `requirements-dev.in`, danach
   `bash scripts/lock_requirements.sh` (`docs/development-teil-4.md`,
   „Lock-Dateien“).

4. **Pre-Commit-Hooks aktivieren** (empfohlen):
   ```bash
   pre-commit install
   ```
   Das aktiviert lokale Checks bei jedem `git commit` (ruff, mypy `--strict`,
   Bandit, Secret-Scan, C901-Komplexitäts-Gate, Site-Asset-Drift, i18n-Gate
   sowie Whitespace-, Merge-Konflikt-, YAML-/TOML-/JSON- und
   Dateigrößen-Hygiene; siehe `.pre-commit-config.yaml`). Ruff, mypy und
   Bandit kommen dabei aus dem aktiven venv (die Versionen aus
   `requirements-dev.txt`, wie in CI), also im aktivierten venv committen.
   Manuell für alle Dateien ausführen:
   ```bash
   pre-commit run --all-files
   ```

## Workflow für Entwickler

Wir nutzen eine vereinheitlichte CLI (`src.cli`) für die wichtigsten Aufgaben.

### Tests ausführen
Vor jedem Commit sollten die Tests durchlaufen:
```bash
python -m pytest
```

### Code-Style und Typprüfung
Wir nutzen `ruff` für Linting und `mypy` für Typprüfung. `checks` führt
zusätzlich Bandit, den Secret-Scanner, das C901-Gate, das i18n-Gate und
`pip-audit` aus.
```bash
python -m src.cli checks --fix
```

### Feed lokal bauen
Um Änderungen am Feed-Generator zu testen:
```bash
# Beispiel: Nur Wiener Linien und ÖBB aktivieren, Baustellen
# und Stammstrecke deaktivieren
export WL_ENABLE=true
export OEBB_ENABLE=true
export BAUSTELLEN_ENABLE=false
export STAMMSTRECKE_ENABLE=false
python -m src.cli feed build
```
Der Output liegt dann unter `docs/feed.xml`.

> ℹ️ Ein `VOR_ENABLE` existiert nicht (mehr): VOR ist seit der
> 2026-05-11-Konsolidierung kein eigenständiger Disruption-Provider
> mehr — die VOR/VAO-API treibt ausschließlich den
> Stammstrecken-Monitor, der über `STAMMSTRECKE_ENABLE` gesteuert
> wird.

## Pull Requests (PRs)

1. **Feature-Branch erstellen:**
   Arbeite nie direkt auf `main`. Erstelle einen Branch wie `feature/mein-neues-feature` oder `fix/issue-123`.

2. **Kleine Commits:**
   Zerlege Änderungen in logische, atomare Commits mit aussagekräftigen Nachrichten.

3. **Tests schreiben/anpassen:**
   Jede Änderung an der Logik benötigt einen entsprechenden Test in `tests/`. Wenn du einen Bug fixest, schreibe zuerst einen Test, der den Bug reproduziert.

4. **CI-Checks beachten:**
   Beim Erstellen des PRs laufen mehrere GitHub-Actions-Workflows als Qualitäts-Gates: Test-Suite (`test.yml`), strikte Typprüfung (`mypy-strict.yml`), Sicherheits-Scan (`bandit.yml`), CodeQL-Analyse (`codeql.yml`), das Komplexitäts-Gate (`complexity-gate.yml`) und bei Änderungen unter `docs/` der Pages-Build (`pages-build-check.yml`). Stelle sicher, dass **alle** grün sind.

## Fehlermeldungen (Issues)

- Beschreibe das Problem präzise (Was hast du erwartet? Was ist passiert?).
- Füge Logs hinzu (siehe `log/errors.log` oder `log/diagnostics.log`).
- Nenne die verwendete Python-Version und das Betriebssystem.

## Dokumentation

Die Dokumentation lebt in `docs/` und in den Docstrings.
- Neue Features müssen in `README.md` oder entsprechenden `docs/`-Dateien dokumentiert werden.
- Nutze Google-Style Docstrings für Python-Funktionen.

## Lizenz

Mit dem Einreichen von Code erklärst du dich einverstanden, dass deine Beiträge unter der MIT-Lizenz des Projekts veröffentlicht werden.

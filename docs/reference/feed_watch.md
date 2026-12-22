# Feed-Wächter

Der Feed-Wächter (`scripts/feed_watch.py`, seit 2026-10-10) prüft nach jedem
Update-Lauf den fertigen **deutschen Feed** (`docs/feed.xml`) gegen die Regeln,
die seit September 2026 aus Audits und Entscheidungen des Betreibers entstanden
sind, und vergleicht, was die Quellen geliefert haben, mit den letzten sieben
Tagen. Er meldet nur, wenn eine Regel verletzt ist.

## Warum

Die meisten Fehler des Feeds hat bisher erst ein Audit gefunden, Stunden bis
Wochen nachdem sie auf dem TV standen:

* Am 09.10.2026 übernahm eine Haltestellen-Anzeige der Linie 25 vom 07.10.
  („25: Ersatzbus 26E hält Karl-Waldbrunner-Platz …“) GUID und erste Sichtung
  einer Verspätung von 09:36 und stand von 12:01 bis 22:02 als neue Störung im
  Feed, bis auf Platz 2 (behoben in #1993).
* Bei ÖBB fehlte seit September in 59 von 106 Texten der zweite Satz, der sagt,
  was noch gilt („Planen Sie derzeit noch bis zu 10 Minuten mehr Reisezeit
  ein.“), weil der erste Satz mit beiden Stationen in Langform den Platz nahm
  (behoben in #1993).
* „2/71: Polizeieinsatz [Seit 13:08]“ stand am 09.10. ab 20:30 für einen
  Einsatz ab 20:08: Umgeschriebene Anzeigetafeln behielten ihre alte Startzeit
  (PR #2001).

Ein Wächter fängt solche Fälle am selben Tag, auch neue, wenn Wiener Linien,
ÖBB oder die Stadt Wien ihre Daten so ändern, wie es kein Audit vorhersieht.

## Inhaltsfunde werden nie rot

Entscheidung des Betreibers (Michael, 2026-10-10, für den Health check, hier
übernommen): „Der Check soll nur auf rot, wenn der Abruf nicht funktioniert.
Wenn die Technik funktioniert gehört er auch auf grün.“

Eine verletzte Feed-Regel ist ein Inhaltsfund: Abruf, Bau und Veröffentlichung
haben funktioniert. Darum

* ändert der Wächter den Feed nie und hält die Veröffentlichung nie auf: Er
  läuft vor dem Commit, damit sein Stand im selben Commit landet, endet aber
  immer mit Exit-Code 0, auch wenn er selbst scheitert (dann steht der Fehler
  im Feld `error` seines Stands); der Workflow-Schritt hat zusätzlich
  `continue-on-error` und ein Zeitlimit von zwei Minuten;
* zeigt der Health check seine Funde nur als Hinweis (ℹ️, `::warning`), nie
  als Fehler (Prüfung `Feed-Wächter` in `scripts/health_check.py`). Konnte der
  Wächter selbst nicht prüfen (Feld `error`), ist die Prüfung seit 2026-10-28
  rot, ebenso die Prüfung `Nebenschritte`, wenn sein Schritt scheiterte (etwa
  am Zeitlimit): Ein Nebenschritt, der nicht laufen kann, soll auffallen
  (Michael, 2026-10-28: „Ich tendiere zu ‚er soll rot werden‘, denn ein Fehler
  sollte auffallen.“). Ein Inhaltsfund bleibt ein Hinweis;
* bleibt der Update-Lauf grün; Funde erscheinen als gelbe Annotation.

Wer später einen Wächter-Fund rot machen will, ändert diese Entscheidung und
muss sie mit dem Betreiber klären. Rot bleibt dem Health check vorbehalten,
wenn ein Abruf nicht funktioniert oder der Feed seit vier Stunden nicht neu
gebaut wurde.

## Meldeweg

| Wo | Was |
| --- | --- |
| Job-Protokoll des Update-Laufs | je Fund eine `::warning`-Annotation „Feed-Wächter: <Regel>“ und eine Tabelle in der Job-Zusammenfassung |
| `data/feed_watch.json` | Stand des letzten Laufs: Funde, seit wann jede Regel verletzt ist, Vergleichswerte der Quellen; landet im Commit des Laufs |
| Health check | Prüfung `Feed-Wächter`: „OK — alle Regeln halten“ oder „HINWEIS — n Regel(n) verletzt: …“ |
| GitHub-Issues (Label `feed-waechter`) | je verletzter Regel ein Issue „Feed-Wächter: <Regel>“, damit der Fund am selben Tag per Mail ankommt |

Issues: Der Wächter öffnet je Regel höchstens eines. Steht schon ein offenes
mit demselben Titel, nutzt er es; wurde eines vor weniger als 24 Stunden
geschlossen, öffnet er es wieder, statt ein neues anzulegen. Hält die Regel in
zwei Läufen in Folge, schließt er es mit einem Kommentar. Dafür hat der Job in
`update-cycle.yml` das Recht `issues: write` (`FEED_WATCH_ISSUES=1`
schaltet die Issues ein). Das Recht gilt für den ganzen Job; seit 2026-11-04
nutzt es außerdem der Schritt, der das Issue `ifttt-ausfall` des
Takt-Fallbacks schließt. Dass nur diese beiden Schritte es nutzen, ist
Absprache, keine technische Grenze: `actions/checkout`
legt das Token für den späteren Push im Checkout ab, jeder Schritt könnte es
lesen. Fehlt das Recht oder antwortet GitHub nicht, steht eine Warnung im
Protokoll, und der nächste Lauf versucht es wieder. Lesen und Ändern
(GET, PATCH) wiederholt der Wächter bei Netzfehlern, Anlegen (POST) nicht:
hat GitHub ein Issue oder einen Kommentar angelegt und trotzdem mit einem
Fehler geantwortet, entstünde es sonst doppelt (seit 11.10.2026).

Entscheidung des Betreibers (Michael, 2026-10-11, 01:13 Wiener Zeit, Karte „Darf der
Update-Lauf für Wächter-Funde GitHub-Issues anlegen?“, Antwort „Issues
anlegen“): Der Update-Lauf bekommt `issues: write`. Grund: Ein Fund, den
niemand sieht, wiederholt den Fall vom 09.10., als der Ticker der Linie 25
zehn Stunden im Feed stand, bis auf Platz 2. Ein Issue löst die Mail von GitHub am selben
Tag aus; Protokoll und Health check allein sieht nur, wer nachschaut. Das
Recht erlaubt nur Issues, keinen Code. Die Gegenoption „Nur Hinweis“ (kein
neues Recht) ist damit verworfen; wer die Issues des Wächters abschalten
will, entfernt `FEED_WATCH_ISSUES` aus `update-cycle.yml`. `issues: write`
bleibt, solange der Takt-Fallback sein Issue `ifttt-ausfall` dort schließen
lässt (seit 2026-11-04).

## Die Regeln

Rang wie in `AGENTS.md`: Rang 1 verdrängt Meldungen, Rang 2 verfälscht, was
am TV steht.

| Regel | Rang | Verletzt, wenn | Grundlage |
| --- | --- | --- | --- |
| `doppelter-eintrag` | 1 | zwei Einträge dieselbe GUID oder denselben Titel haben | zehn Plätze am TV |
| `anzahl` | 1 | der Feed nicht genau `MAX_ITEMS` (10) Einträge hat | zehn Folien in EasySignage |
| `meldung-uebersprungen` | 1 | der Gesundheitsbericht des Baus (`docs/feed-health.json`, Schlüssel `skipped_items`; Pfad aus `FEED_HEALTH_JSON_PATH`, Option `--health-json`; im Update-Lauf besteht die Datei nur während des Laufs, lokal bleibt sie bis zum nächsten Bau liegen) eine Meldung nennt, an der die Feed-Kette scheiterte und die der Bau deshalb übersprang; je Meldung ein Fund mit Quelle, Titel, Fehlerklasse und Stelle im Code. Fehlt der Bericht oder der Schlüssel, gibt es keinen Fund | Code-Audit 10.11.2026, [`architecture.md`](../architecture.md), §10 |
| `alte-meldung-als-neu` | 1 | ein Eintrag als heutige Störung erscheint („[Heute]“ oder „[Seit hh:mm]“), dessen Meldung (`pubDate`) mehr als 24 Stunden vor seiner ersten Sichtung (`first_seen`) liegt, ebenso sein Beginn (`starts_at`), sofern der Feed einen nennt, und den der Bau erst kurz kennt: Die erste Sichtung liegt höchstens 24 Stunden vor dem Bau (`NEW_IN_FEED`, so lang wie das Fenster des Builders für aktuelle Störungen, `_CURRENT_INCIDENT_WINDOW`; seit 10.11.2026). Ein länger bekannter Eintrag, der am letzten Tag seines Zeitraums „[Heute]“ zeigt, ist kein Fund | Linie 25, 09.10. (#1993); R95, 10.11. |
| `seit-zu-frueh` | 2 | eine Störung „[Seit hh:mm]“ zum ersten Mal erscheint, die Zeit mehr als drei Stunden vor dem Bau liegt, keine ihrer Linien im vorigen Bau (höchstens zwei Stunden alt) als Störung stand und der vorige Bau Platz hatte (einen Eintrag, der keine Störung „Seit hh:mm“ war); einmal gefunden, bleiben dieselben Linien an diesem Tag gemeldet, solange ihre „Seit“-Zeit höchstens eine Stunde nach der gefundenen liegt | „2/71 [Seit 13:08]“, 09.10. (PR #2001) |
| `oebb-zweiter-satz` | 2 | der zweite Satz des ÖBB-Texts (aus dem Cache, ohne Höflichkeitssätze) fehlt, obwohl er neben den ersten Satz passen würde, wenn dieser die Stationen weglässt, die der Titel nennt | #1993 |
| `zeitzeile` | 2 | die Beschreibung nicht mit einer Zeitzeile in einer der Formen von `format_local_times` endet (Heute, Seit heute, Seit hh:mm, Seit/Bis/Am/Ab <Tag>, Ab <Tag> bis <Tag>), Wörter mit U+00A0 verbunden | Entscheidungen 02./03.10., #1971 |
| `ende-vorbei` | 2 | die Zeitzeile ein Ende vor heute nennt, eine „Seit“-Zeit nach dem Bau, oder der Text einer heutigen Störung „Voraussichtlich bis <Uhrzeit>“ sagt, obwohl die Uhrzeit vorbei ist. Die Uhrzeit gehört wie im Builder zum Tag der jüngsten Zeit des Eintrags und liegt mehr als drei Stunden davor am Folgetag; Zeitpunkte werden in UTC verglichen, in der doppelten Stunde am Ende der Sommerzeit zählt der spätere, der nicht nach dem Bau liegt (seit 11.10.2026) | #1975 |
| `textlaenge` | 2 | die Beschreibung ohne Zeitzeile länger als 180 Zeichen ist | Schnitt in EasySignage |
| `hoeflichkeitssatz` | 2 | „Wir bitten um Entschuldigung“ im Text steht | #1993 |
| `quelle-leer` | Quelle | der Cache eines Anbieters leer ist, obwohl er in den letzten sieben Tagen im Median mindestens fünf Meldungen hatte | — |
| `quelle-einbruch` | Quelle | eine Rohantwort (`data/raw/`) weniger als halb so viele Meldungen hat wie in den schwachen Stunden der letzten sieben Tage, dem Wert, den höchstens jeder zehnte Lauf unterschreitet (`SOURCE_QUIET_SHARE`; Median mindestens 10; bis 22.12.2026 galt die Hälfte des Medians) | WL ab 12.12.2026 (#2261), siehe unten |
| `quelle-ohne-antwort` | Quelle | WL, ÖBB oder Baustellen seit mindestens zwei Stunden keine brauchbare Antwort gaben (Exit-Code des Abrufs nicht 0, der Feed läuft mit der letzten guten Antwort) oder der Stammstrecken-Abruf bei der VAO seit mindestens zwei Stunden keinen Erfolg hatte (`cache/stammstrecke/poll_status.json`, `last_success`) | WL 21.10.2026, siehe unten |
| `vao-version` | Quelle | der Stammstrecken-Monitor in den letzten 45 Minuten die VAO-Version gewechselt hat (`cache/stammstrecke/vao_version.json`, `previous` → `version`, automatische Wahl seit 29.10.2026); meldet so den Lauf des Wechsels und den nächsten | v1.13.0 → v1.12.0 am 28.10.2026 |
| `verwurf-sprung` | Quelle | der Anteil der beim Abruf verworfenen Meldungen (`data/raw/*/verworfen.json`) um mehr als 25 Prozentpunkte von seinem Median der letzten sieben Tage abweicht | — |
| `feed-alter` | Betrieb | der Feed beim Lauf des Wächters älter als 90 Minuten ist | — |

`quelle-ohne-antwort` und `feed-alter` sind Frühwarnungen (Betreiberentscheidung 2026-10-28, Karte
„Linie, Issue als Frühwarnung“): Ihr Issue kommt vor dem Rot des Health checks, der eine Quelle nach
drei Stunden ohne brauchbare Antwort und einen Feed nach vier Stunden ohne Bau rot färbt. Der Health
check liest dafür den Abrufstand, den der Wächter in `data/feed_watch.json` unter `fetch` festhält.
Alle anderen Regeln prüfen Inhalt oder Quelle und werden nie rot, auch `meldung-uebersprungen` nicht (ein Issue für die Regel, nicht je Meldung; weitere übersprungene Meldungen stehen in den Annotationen des Laufs und in `data/feed_watch.json`). Die ganze Linie (rot, Issue,
Hinweis): [`architecture.md`](../architecture.md), §7, „Alarmwege: rot, Issue, Hinweis“.

Die Quellen-Regeln außer `quelle-ohne-antwort` brauchen mindestens 24 Läufe der letzten sieben Tage als
Vergleich; nach dem ersten Lauf schweigen sie also rund zwölf Stunden.
`seit-zu-frueh` braucht den vorigen Bau und greift ab dem zweiten Lauf.

### Quelle ohne frische Antwort (seit 2026-10-23)

Entscheidung des Betreibers (Michael, 2026-10-23, 18:42 Wiener Zeit, auf den
Vorschlag aus der Prüfung der Workflows dieser Woche: „ja, bitte. Das klingt
sehr gut und sinnvoll“). Anlass: Am 21.10.2026 antworteten die Wiener Linien
von 16:00 bis 23:00 Wiener Zeit auf beiden Listen mit 502 Bad Gateway. Die 15
Update-Läufe dieser Zeit blieben grün und bauten den Feed mit der letzten
guten WL-Antwort von 15:30; neue und erledigte WL-Meldungen erschienen sieben
Stunden lang nicht. Rot wurde nur der Health check um 18:49, weil er gerade
in dieses Fenster fiel; GitHub startet ihn nur wenige Male am Tag, die
Läufe um 13:22 und 23:23 waren grün. Der Update-Lauf dagegen kommt alle
30 Minuten (IFTTT). Am selben Abend scheiterte von 17:31 bis 20:01 auch der
Stammstrecken-Abruf bei der VAO.

So liest die Regel ihre Quellen:

* **WL, ÖBB, Baustellen:** Der Schritt „Refresh free-API caches in
  parallel“ gibt die Exit-Codes der drei Abrufe als Ausgabe `exit_codes`
  weiter (`wl=0 oebb=1 baustellen=0`), der Wächter liest sie aus
  `FEED_WATCH_FETCH_EXIT`. 0 heißt frische Antwort; jeder andere Code (1, 2,
  3, 124, 137) heißt, dass der Feed ganz oder teilweise mit der letzten guten
  Antwort läuft. `data/feed_watch.json` hält unter `fetch` je Quelle die Zeit
  der letzten frischen Antwort (`last_ok`). Fehlt ein Exit-Code (Schritt
  abgebrochen, lokaler Lauf), bleibt der Stand unverändert und es gibt keinen
  Fund. Scheitert eine Quelle schon, bevor der Wächter je eine frische
  Antwort sah, zählt die Zeit ab ihrem ersten gescheiterten Lauf.
* **Stammstrecke (VAO):** Der Abruf führt seinen Stand selbst in
  `cache/stammstrecke/poll_status.json`; die Regel misst ab `last_success`.
  Ein Lauf, der den Abruf wegen des Tageslimits auslässt, ändert die Datei
  nicht, die Zeit läuft also weiter.

Schwelle zwei Stunden: Vom 01. bis 23.10.2026 (1 087 Läufe mit Abruf) dauerte
jeder andere Ausfall höchstens eine Stunde (WL 07.10. 13:30–14:00 mit
Zeitüberschreitung, ÖBB 14.10. 15:00–15:30, sonst einzelne Läufe), der
VAO-Abruf war außer am 21.10. nie länger als eine Stunde ohne Erfolg. Die
Regel ist wie die übrigen nie rot und meldet über ein Issue; das Issue
schließt sich, sobald die Quelle zwei Läufe in Folge wieder antwortet. Der
Health check bleibt, wie er ist: rot, wenn sein eigener Abruf scheitert.

### Bewusst nicht geprüft

* **Frühe Enden aus dem Text** (44A, 93A, 96A, N91, 65A, 66A) sind kein Fehler:
  Eine WL-Meldung endet an dem Ende, das ihr Text nennt (#1914, #1990, #1991).
  Der Wächter prüft Enden nur auf „schon vorbei“.
* **Reihenfolge** der Plätze: Die Regeln dazu (#1952) hängen von Zuständen ab,
  die der Feed nicht trägt (geplant oder ungeplant, Wiederausgabe). Nur ihre
  sichtbare Folge, eine alte Meldung als neue Störung, ist eine Regel.
* **Baustellen-Regeln** (#1972, #1992), **Verwürfe einzelner Meldungen** und
  **Bezug zu Wien** bei ÖBB (#1959): Sie brauchen die Logik des Abrufs selbst;
  ein zweiter Nachbau im Wächter könnte nur denselben Fehler zweimal machen.
* Der **englische Feed** (Rang 3).
* Eine „Seit“-Zeit, die sich bei einer Linie, die schon als Störung im Feed
  stand, um Stunden nach vorne verschiebt: WL bündelt dann oft eine ältere,
  echte Meldung derselben Linie (11 am 08.10.: Rettungseinsatz seit 07:22
  neben einem eigenen ab 12:11). Das ließe sich am Feed allein nicht von der
  Restlücke aus PR #2001 („71 [Seit 13:10]“ ohne Störungsmeldung) unterscheiden.

## Rückprüfung (2026-10-10)

Jede Regel lief über alle 1 975 Stände von `docs/feed.xml` vom 01.09. bis
10.10.2026 (mit dem ÖBB-Cache desselben Commits, der Stand von Lauf zu Lauf
weitergegeben) und die Quellen-Regeln über 720 Stände der Caches und
Rohantworten vom 10.09. bis 10.10. (Rohantworten ab 04.10.). Zeiten in Wiener
Zeit.

| Regel | Laut | Danach still |
| --- | --- | --- |
| `doppelter-eintrag` | 14 Läufe: 03.09. („Wien Hauptbahnhof ↔ Wien Stadlau“ zweimal), 30.09. und 01.10. („D: Gleisbauarbeiten“ zweimal) | ja |
| `alte-meldung-als-neu` | 28 Stände am 09.10. von 12:01 bis 22:02: „25: Ersatzbus 26E hält …“ | ja |
| `seit-zu-frueh` | 3 Läufe am 09.10. ab 20:30: „2/71: Polizeieinsatz [Seit 13:08]“, dann „2“ und „71“ | ja |
| `oebb-zweiter-satz` | 169 Läufe an 28 Tagen vom 02.09. bis 09.10. | seit #1993 (09.10. 22:00) |
| `zeitzeile` | jeder Lauf bis 06.10. (frühere Formen „01.09.2026 – 02.09.2026“, Abstand U+202F) | seit #1971 (06.10. 17:21) |
| `ende-vorbei` | 3 Läufe: 09.09. 00:00 („[Am 08.09.2026]“), 19.09. 00:02 | ja |
| `textlaenge` | 51 Läufe am 10. und 11.09. (Baustelle Märzstraße, 184 Zeichen) | ja |
| `anzahl`, `hoeflichkeitssatz`, `feed-alter` | nie | — |
| `quelle-leer`, `quelle-einbruch`, `verwurf-sprung` | nie (auch nicht beim Rückgang der Baustellen von 15 auf 2 am 06.10. durch #1972: Leer ist erst 0, und ein Cache mit weniger als fünf Meldungen zählt nicht) | — |

Am 07., 08. und 10.10. war keine Regel verletzt.

`quelle-ohne-antwort` (2026-10-23) lief über alle 1 087 Update-Läufe mit
Abruf vom 01. bis 23.10.2026 (Exit-Codes aus den Annotationen der Läufe, der
VAO-Stand aus der Git-Historie von `poll_status.json`, der Stand von Lauf zu
Lauf weitergegeben): laut nur am 21.10., für die Wiener Linien in den Läufen
von 18:02 bis 23:02 („seit 2 h 30 min keine brauchbare Antwort (Abruf endet
mit Exit 1); der Feed nutzt die letzte gute Antwort von 21.10. 15:32“), für
die VAO von 19:02 bis 20:02; in allen anderen Läufen still.

Dazu lief `oebb-zweiter-satz` über die mit dem heutigen Code gebauten Texte
aller 224 mehrsätzigen ÖBB-Meldungen im Cache seit Juni: ein Fund. „Wien
Meidling ↔ Wien Liesing“ („… zwischen Wien Meidling Bahnhof (U) und Liesing
(Wien) Zugfahrten voraussichtlich 23:00 Uhr nur eingeschränkt möglich.“):
Die Vorlage des Builders erkennt „voraussichtlich“ ohne „bis“ nicht, behält
die Stationen und lässt den zweiten Satz („Es kommt zu vereinzelten
Zugausfällen und Verspätungen bis zu 10 Minuten.“) weg. Behoben am 11.10.
(Builder liest den Ort aus dem Satzbau statt aus der Vorlage, siehe
`docs/architecture.md`, ÖBB: der zweite Satz); seither meldet die Regel über
alle ÖBB-Texte seit Juni nichts mehr. Bauankündigungen („… zwischen A und B
am 01.11.2026 … keine S45-Züge fahren.“) deckt die Regel nicht ab: Ihr
Ortsmuster endet vor „bis“, „derzeit“, „keine“ und ähnlichen Wörtern, nicht
vor einem Datum.

### Rückprüfung `alte-meldung-als-neu` (2026-11-10)

Die Regel meldete zweimal einen Eintrag, an dem nichts falsch war: Arbeiten
am letzten Tag ihres gemeldeten Zeitraums.

* 30.10.2026, „54A/54B: Bauarbeiten“ (Issue #2086): Meldung vom 21.10.,
  Zeitraum damals bis 30.10. 15:00. Der Eintrag stand seit 28.10. 17:01
  unter einer neuen GUID im Feed (davor seit 26.10. unter einer anderen),
  seine erste Sichtung war deshalb der 28.10. Ab dem Bau um 15:00 stand
  unter derselben GUID eine neue Meldung mit Ende 10.11. 09:00.
* 10.11.2026, „R95: Wien Hauptbahnhof ↔ Felixdorf“ (Issue #2190): Meldung
  vom 19.12.2025, erste Sichtung durch den Bau am 24.05.2026, Bauarbeiten an
  einzelnen Tagen vom 10.02. bis 10.11. Unter den zehn Einträgen stand er in
  den geprüften Ständen nur am 10.11.

Die Zeitzeile „[Heute]“ stimmte in beiden Fällen: Der gemeldete Zeitraum
endete an diesem Tag. Die Regel las „[Heute]“ als „heute neu“, ohne zu
prüfen, wie lange der Bau den Eintrag schon kennt. Bei Linie 25 waren es
Stunden (erste Sichtung 09.10. 09:36, im Feed ab 12:01), bei den beiden
anderen 31 Stunden und 170 Tage.

Seither meldet die Regel einen Eintrag nur, wenn seine erste Sichtung
höchstens 24 Stunden vor dem Bau liegt (`NEW_IN_FEED`). Das Fenster ist so
lang wie jenes, in dem der Builder eine Störung als aktuell führt
(`_CURRENT_INCIDENT_WINDOW`); ein Test hält beide gleich lang. Die Regel
bleibt ohne Zustand.

Die Regel vor und nach der Änderung lief über die 2 206 Stände von
`docs/feed.xml` vom 29.09. 18:00 bis 10.11.2026 17:30 (Wiener Zeit). Ein
Stand ist ein Commit, der den Feed ändert, fast immer ein Update-Lauf oder
ein Neubau:

| Fassung | Stände mit Fund | Funde |
| --- | --- | --- |
| bis 10.11. | 98 | Linie 25 (28 Stände am 09.10. von 12:01 bis 22:02), 54A/54B (30 Stände am 30.10. von 00:00 bis 14:00), R95 (40 Stände am 10.11. ab 00:01) |
| mit Fenster (#2193) | 28 | Linie 25, dieselben 28 Stände mit demselben Text |

Der Wächter selbst läuft nur in Update-Läufen. Er meldete 54A/54B in 29
Läufen und R95 in 35 Läufen, zuletzt um 17:01; am 09.10. gab es ihn noch
nicht.

Was die Regel am Feed nicht erkennen kann:

* Ein Eintrag mit alter Meldung, den der Bau höchstens 24 Stunden vorher zum
  ersten Mal sah und der als heutige Störung erscheint, ist ein Fund, auch
  wenn keine Verwechslung dahintersteht; das zeigt nur der Blick auf die
  Quelle. In den geprüften Ständen gab es keinen solchen Fund: Der einzige
  Fund im Fenster war Linie 25, und dort war es eine Verwechslung. 54A/54B
  lag mit 31 Stunden knapp außerhalb.
* Ein Fund endet spätestens 24 Stunden nach der ersten Sichtung, auch wenn
  der Eintrag dann noch als heutige Störung im Feed steht; zwei Läufe später
  schließt sich das Issue. Linie 25 verließ den Feed zwölfeinhalb Stunden
  nach der ersten Sichtung. Geprüft und verworfen: den gefundenen Eintrag
  über das Fenster hinaus zu merken. Das verlängert auch einen Fund ohne
  Verwechslung auf den ganzen Tag, hält bei einem täglich wiederkehrenden
  „[Heute]“ ohne Grenze an und reißt ab, sobald der Eintrag für einen Lauf
  aus den zehn Plätzen fällt.
* Erscheint die alte Meldung erst mehr als 24 Stunden nach der ersten
  Sichtung des übernommenen Eintrags als heutige Störung, etwa weil ihr
  Zeitraum erst Tage später endet, meldet die Regel nichts. Im Feed sieht
  dieser Fall aus wie R95 und 54A/54B.
* Der Builder ordnet eine angekündigte Maßnahme ab ihrem Beginn als neu ein
  (`announced_start`, `_sort_moment`). Der Feed nennt diesen Zeitpunkt
  nicht, nur die erste Sichtung und den Beginn der gezeigten Meldung.
  Übernimmt eine alte Meldung die Identität eines solchen Eintrags, kann sie
  vorne stehen, ohne dass der Wächter es erkennt. Die Regel ohne Fenster
  fand in den geprüften Ständen nur Linie 25, 54A/54B und R95, und keiner
  davon war dieser Fall.

Geprüft und verworfen: eine Regel „dieselbe GUID zeigt plötzlich eine ältere
Meldung“. In den 2 206 Ständen geht das Veröffentlichungsdatum unter
derselben GUID siebenmal um mehr als einen Tag zurück. Einmal ist es
Linie 25. In den sechs anderen Fällen behält eine angekündigte Maßnahme
ihren Titel (Demonstration am 10.10. und 22.10., „1/2/71/D: Veranstaltung“
am 25.10., „1/2/71/D: Nationalfeiertag“ zweimal am 26.10.) oder verliert nur
den Zusatz „& Fahrtbehinderung Veranstaltung“ (Linie 18, 08.11.).

### Rückprüfung `quelle-einbruch` (2026-12-22)

Entscheidung des Betreibers (Michael, 2026-12-22, 13:44 Wiener Zeit, Karte
„Soll der Feed-Wächter nur noch bei einem echten Einbruch einer Quelle ein
Issue öffnen?“): „Ja, Schwelle umstellen“.

Anlass: Das Issue #2261 („Quelle liefert deutlich weniger“) ging vom 12. bis
21.12.2026 26-mal auf und wieder zu, obwohl keine Quelle ausfiel. In der
Nacht auf den 12.12. endeten die Gleisbauarbeiten der Linien 25, 26 und 27;
mit ihren Dauer-Anzeigen sank die Zahl der WL-Störungen auf Dauer, in den
schwachen Stunden von 26 auf 8. Im Lauf eines Tages schwankt sie um ein
Mehrfaches (am 11.12. zwischen 24 und 191). Die Regel verglich jeden Lauf mit
der Hälfte des Medians der letzten sieben Tage und fand deshalb schwache
Stunden zu niedrig, bis der Median nach gut einer Woche gefolgt war.

Seither ist der Vergleichswert die schwache Stunde der Quelle selbst: der
Wert, den höchstens jeder zehnte Lauf der letzten sieben Tage unterschreitet.
Beide Fassungen liefen über die Zählungen aller 3 486 Update-Läufe vom
11.10.2026 01:31 bis 22.12. 13:31 (Wiener Zeit; Proben aus der Git-Historie
von `data/feed_watch.json`), samt dem Öffnen und Schließen der Issues:

| Vergleichswert | Läufe mit Fund | Issue geht auf |
| --- | --- | --- |
| Median (bis 22.12.) | 140 | 27-mal, ab 12.12. 02:00 |
| schwache Stunden | 28 | 2-mal, 12.12. 02:30 und 12.12. 23:30 |

Alle Funde betreffen die WL-Störungen. Die vier anderen Zählungen (WL-Hinweise,
ÖBB, Baustellen als Linien und Punkte) schwanken wenig; für sie war und ist
die Regel still.

Nachgestellte Ausfälle, in jedem fünften Lauf eingesetzt, anteilig gefunden:

| Antwort der WL-Störungen | Median | schwache Stunden |
| --- | --- | --- |
| leer oder eine Meldung | 100 % | 100 % |
| ein Zehntel der echten Zahl | 99 % | 97 % |
| ein Viertel der echten Zahl | 94 % | 83 % |

Bei den anderen Zählungen finden beide Fassungen diese drei Fälle gleich oft.
Die Regel ist also bei einer Antwort, die tagsüber nur zum Teil ankommt,
etwas weniger empfindlich. Bleibt eine Antwort ganz aus, meldet das
`quelle-ohne-antwort`.

Geprüft und verworfen: das Minimum der sieben Tage (eine einzige zu kleine
Antwort machte die Regel eine Woche lang blind) und der Median derselben
Tageszeit (35 Öffnungen, die ersten schon am 29.11.).

## Eine Regel ergänzen

1. Regel in `RULES` eintragen (Kennung, Titel, Rang, Begründung) und eine
   Prüffunktion schreiben, die nur den Feed, den ÖBB-Cache oder die
   Quellen-Zählung liest. Ausnahmen sind `quelle-ohne-antwort` und
   `vao-version` (Abrufstand und VAO-Version) und `meldung-uebersprungen`:
   Sie liest den Gesundheitsbericht des Baus, der nur während des Laufs
   besteht; für sie gibt es deshalb keine Historie zum Zurückprüfen
   (Schritt 2).
2. Vor dem Merge über die Feed-Historie zurückprüfen (alle Stände von
   `docs/feed.xml` aus `git log`, der Stand von Lauf zu Lauf weitergegeben):
   An guten Tagen still, an den Tagen des Fehlers laut. Hält eine Regel an
   einem guten Tag nicht, ist sie keine harte Regel.
3. Tests mit echten Feldformen in `tests/test_feed_watch/`; Doku hier und
   im CHANGELOG.

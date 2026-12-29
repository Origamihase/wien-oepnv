[Architektur-Karte — Wien ÖPNV Feed](architecture.md), Teil 17.

## 23. Überschrift einer WL-Anzeige, die nur die Linie nennt (seit 2026-12-29)

Über ihre Anzeigetexte (`stoerungkurz`) bei Sperren der U-Bahn setzen die
Wiener Linien oft eine Überschrift. Sie nennt nur die Linie, und WL schreibt
sie jedes Mal anders:

| Überschrift | Darunter | Zuletzt |
|---|---|---|
| `**Störung U2**` | Kein Betrieb zwischen Rathaus > und Schottenring > | 28.12.2026 |
| `U2 Störung` | Kein Betrieb zwischen Rathaus und Schottenring | 11.12.2026 |
| `Linie U4` | Kein Betrieb zw.Heiligenstadt und Schottenring | 27.11.2026 |
| `Störung Linie U2` | Kein Betrieb zwischen Schottenring und Schottentor | 22.07.2026 |

Titel und Text der Meldung enthalten sie beide. Im WL-Cache seit 15.05.2026
stehen 28 solche Meldungen, alle von der U-Bahn. Bis 2026-12-29 kannte keine
Regel sie als Überschrift. Im Feed stand:

- „U2: \*\*Störung U2\*\* Kein Betrieb zwischen Rathaus und Schottenring“ über
  einem Text, der nur aus der Zeitzeile bestand (28.12.2026, 17:33; KI-Wächter,
  Issue #2285),
- „U4: Linie U4 Kein Betrieb zw.Heiligenstadt und Schottenring“ über demselben
  Satz (27.11.2026, 17:30 bis 23:00),
- „U2: Störung, Schadhaftes Fahrzeug“ für einen einzigen Vorfall (11.12.2026).

Die Regel (`plain_line_heading` in `src/feed_build/wl_line_heading.py`, erster
Schritt von `_post_filter_wl`; Abruf und GUID bleiben, wie sie sind):

- Zwei oder mehr Sternchen hintereinander sind WLs Auszeichnung und fallen weg.
  Die ausgezeichneten Wörter am Anfang bleiben eine eigene Tafelzeile, auch wo
  WL keinen Zeilenumbruch setzt („\*\*Störung U2\*\* Kein Betrieb …“,
  09.09.2026).
- Eine Überschrift, die nur das Wort „Störung“ und alle Linien der Meldung
  nennt, heißt in jeder Schreibweise „Störung“; die Linie steht schon vor dem
  Doppelpunkt. Damit gilt die Regel für jede mehrzeilige Anzeigetafel
  (Betreiberentscheidung 2026-12-03, „erste Zeile Titel, Rest Text“): „U2:
  Störung“ über „Kein Betrieb zwischen Rathaus und Schottenring.“, englisch
  „U2: Disruption“.
- „Linie U4“ ohne das Wort zählt nur bei der U-Bahn als solche Überschrift.
  Dort stand sie sieben Mal über einer Sperre, und kein Anzeigetext der U-Bahn
  meldet geplante Arbeiten, ohne sie zu nennen. „Linien 25 und 26“ dagegen
  stand ab 14.09.2026 über „Betrieb ab Josef-Baumann-Gasse“, geplanten
  Gleisbauarbeiten.
- Alles andere bleibt: eine Überschrift mit Ursache („\*\*Verspätung\*\*“ über
  „Schadhaftes Fahrzeug“, Linie 9, 18.09.2026, jetzt ohne Sternchen), eine, die
  nur einen Teil der Linien nennt, ein Satz, der klein weitergeht, und jeder
  Hinweis.

Neben WLs ausführlicher Meldung zum selben Vorfall:

- „Störung“ sagt, dass etwas passiert ist, nicht was. Nennt eine andere Meldung
  des Vorfalls die Ursache, zählt „Störung“ nicht als zweite
  (`_known_incident` in `src/feed_build/wl_tickers.py`): „U2: Schadhaftes
  Fahrzeug“. Allein ist es eine Störungsursache; der Beginn steht als „[Seit
  hh:mm]“, und Gemini wird nicht gefragt (§14). Zu geplanten Arbeiten kommt die
  Meldung nicht (Betreiberentscheidung 2026-11-03): „U4: Bauarbeiten“ und „U4:
  Störung“ bleiben zwei Einträge (28.07.2026).
- „Kein Betrieb zwischen A und B“ der Anzeige und „fährt derzeit nicht zwischen
  A und B“ der ausführlichen Meldung sagen dasselbe, gleich, welches Ende zuerst
  steht (`_closure_said` in `src/feed_build/wl_ticker_text.py`). Der Text nennt
  die Sperre einmal. Am 28.12.2026 um 15:31 stand sie zweimal da, und „Ersatz:
  Linien D, 1 und 71.“ fiel hinter die zwei Sätze, die der Feed zeigt. Eine
  andere Strecke („Kein Betrieb ab Karlsplatz“) steht weiter daneben.

Beim Nachspielen fielen drei verwandte Stellen auf:

- „Kein Betrieb zwischen …“ ist eine Aussage. Die Trennung von Ursache und
  Folge (`_CONSEQUENCE_START_RE`) las „31: Kein Betrieb zwischen Stammersdorf
  und Friedrich-Engels-Platz“ als Ursache „Kein“ über „Betrieb zwischen …“,
  also das Gegenteil. Im Feed stand das nie: WLs letzte solche Titel sind vom
  August, die Trennung gibt es seit 2026-09-25.
- Ein fehlendes Leerzeichen kommt auch im Titel zurück, nicht nur im Text („zw.
  Heiligenstadt“ für „zw.Heiligenstadt“).
- „Störung am Bahnübergang“ neben „Störung an einem Bahnübergang“ (16A, 17A,
  67A und 67B, 06.07. und 14.07.2026) ist eine Ursache; beide stehen mit
  derselben Übersetzung im Glossar.

Englisch: Das Modell schrieb für „Störung“ einmal „Disorder“, einmal
„Interference“, einmal „Malfunction“. Im WL-Glossar heißt das Wort „disruption“;
Epoche 40 des Übersetzungs-Caches erneuert WL-Texte mit diesem Wort. ÖBBs
„technische Störung“ bleibt „fault“.

Nachgespielt, alter gegen neuen Code, jede verschiedene Änderung gelesen: Beim
Zusammenlegen ändern sich 1.697 von 8.990 WL-Ständen seit 15.05.2026, in 70
verschiedenen Fällen; die meisten sind die Linie 31 vom Juli und August. Der
ganze Feed (`build_feed.main()`, deutsch und englisch) über 350 Stände: 293
gleich, 57 mit gewollter Änderung, acht davon auch mit dem echten
Übersetzungsmodell. Die Zeitzeile ändert sich dabei nur bei der U2 vom
11.12.2026: „[Seit 14:32]“, der Beginn aus WLs ausführlicher Meldung, statt
„[Seit 14:49]“ aus der Anzeige.
Tests: `tests/test_wl_line_heading.py`.

## 24. Fehlender Satzpunkt in einem WL-Text (seit 2026-12-29)

Die Wiener Linien lassen zwischen zwei Teilen eines Textes gelegentlich den
Punkt weg. Am 29.12.2026 schrieb die Linie 60A „… umgeleitet. Voraussichtliche
Dauer: 13:45 Uhr Grund dafür ist ein Polizeieinsatz.“, und so stand es im Feed
(KI-Wächter, Issue #2285): „Voraussichtlich bis 13:45 Uhr Grund dafür ist ein
Polizeieinsatz.“, englisch „Expected until 13:45 Grund dafür ist ein police
operation.“

`close_wl_sentences` (`src/feed_build/wl_spacing.py`, im Schritt
`_post_filter_wl` hinter den Abständen) setzt ihn wieder ein, wo der Text
selbst zeigt, dass ein neuer Teil beginnt:

- vor WLs Labels „Voraussichtliche Dauer:“, „Dauer:“, „Grund:“ und „Ersatz:“
  („als Ersatz:“ ist kein Label) und vor „Grund dafür“,
- vor „Die“, „Der“, „Das“ und einem Zeitwort vor „Sie“ („Weichen Sie“). Groß
  schreibt das Deutsche diese Wörter nur am Satzanfang: „… nicht eingehalten
  werden Die Störung dauert …“ (U6, 22.09.2026), „… und Landstraße Weichen Sie
  ersatzweise …“ (2 und 74A, 10.10.2026),
- hinter der Uhrzeit einer „Dauer:“, gleich, welches Großwort folgt.

Unverändert bleiben eine Zeilenschaltung, ein Hinweis in HTML (dort trennen die
Elemente) und der Titel: Der Titel einer Anzeige ist ihr Text in einer Zeile
(„49: Schadhafter Zug Benützen Sie die Linie 52“) und bleibt mit ihm
vergleichbar.

Englisch: Ein Schluss „Grund dafür ist …“ gehört zum Label-Record davor wie
„Grund: …“ (`_REASON_LABEL_RE`, [Teil 13](architecture-teil-13.md)): „Expected
until 13:45. The reason for this is a police operation.“

Beim Nachspielen fielen zwei englische Sätze auf, beide in `en_templates.py`:

- WLs Satz „Die Störung dauert voraussichtlich bis 23:30 Uhr.“ (rund 40
  Meldungen seit Mai) las sich „The disruption lasts from expected to 23:30.“
  Er hat eine Bedeutung und wird ohne Modell geschrieben: „The disruption is
  expected to last until 23:30.“ (`_WL_LASTS_UNTIL_RE`). Das gilt für eine
  Uhrzeit, ein Datum, „Ende August“ und „Betriebsschluss“; jedes andere Ende
  geht wie bisher durchs Modell.
- Ein Datum teilt einen Satz nicht mehr. „Wegen Bauarbeiten … wird die Linie
  34A bis 03. Juni 2026, etwa 17:00 Uhr umgeleitet.“ kam in zwei Hälften ins
  Modell und las sich „line 34A will be up to 03. June 2026, approximately
  17:00 redirected.“ (`_WL_SENTENCE_SPLIT_RE`).

Der Name „Maurer Lange Gasse“ derselben Meldung steht in
[Teil 14](architecture-teil-14.md), „Die Platzhalter“.
Tests: `tests/test_wl_spacing.py`, `tests/test_en_waechter_2285.py`,
`tests/test_wl_expected_end.py`.

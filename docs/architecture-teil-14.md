[Architektur-Karte — Wien ÖPNV Feed](architecture.md), Teil 14.

### Die Platzhalter

Zwei Sorten, bewusst unterscheidbar:

* `XENT<nonce>X<n>X` — **Entitäten** (Marken, Stationsnamen, Kalenderdaten
  wie `27.09.2026`, Linienkennungen, Straßennamen, geschützte Symbole).
  Seit dem EN-Audit vom 2026-10-03 auch freistehende Straßennamen mit einem
  Ortsadjektiv auf „-er“ („Südtiroler Platz“, vorher „South Tyrolean
  square“; Determinative wie „Dieser Platz“ ausgenommen), Hauptbahnhöfe in
  ÖBB-Kurzform („Wien Hbf“, vorher „Vienna Hbf“) und WL-Haltestellen in der
  Komma-Form der Echtzeittexte („Burggasse, Stadthalle“, vorher „city hall“).
  Seit 15.10. gehört „Wien“ direkt vor einem Namen oder hinter ÖBBs „b.“
  (bei) zum Namen und wird mit ihm geschützt (`_WIEN_NAME_RE`, letzter
  Durchgang): „Wien Schedifkaplatz“ (vorher „Vienna Schedifkaplatz“ neben
  „Wien Matzleinsdorfer Platz“), „Wien St.Marx“, „Purkersdorf b.Wien
  Zentrum“, „Gerasdorf b. Wien“. Ein Name bleibt im EN-Feed ein Name, wie
  auf dem Schild; „Wien“ allein („Fahrtrichtung Wien“, „Großraum Wien“) ist
  die Stadt und wird weiter „Vienna“, vor einer Marke („Wien
  Stammstrecke“), Linie oder einem Symbol bleibt es frei. Fehlt vor einem
  Satzanfang der Punkt („Richtung Wien Ab 20 Uhr“), nähme die Regel das
  erste Wort als Namen; das kam in 9.965 echten Texten seit 01.07. nie vor
  (alle 48 Formen „Wien + Großwort“ sind Stationsnamen) und bleibt so,
  Betreiberentscheidung 2026-10-16 „So lassen“.
  Seit den Jules-Audits vom 26. und 27.10. auch Straßennamen im Genitiv
  („Streckensperre des Algenwegs“, vorher „closure of the algae path“;
  ebenso „des Margaretengürtels“, „des Aumannplatzes“). Der englische Text
  nennt sie in der Grundform, wie am Schild: „closure of Algenweg“
  (`_street_names_nominative`). Gattungswörter mit Straßensuffix im
  Genitiv („des Bahnsteigs“, „eines Flohmarktes“, seit der Zweitprüfung
  vom 27.10. auch „des Einstiegs“, „des Spielplatzes“, „des Bahndamms“)
  bleiben übersetzbar (geschlossene Liste `_STREET_COMMON_NOUNS`; geschützt
  stand sonst „closure of Einstieg“ im englischen Text).
  Seit den Jules-Audits vom 28. und 29.10. auch Straßennamen mit
  Präposition, wenn diese mitten im Satz großgeschrieben steht („im Bereich
  An den Eisteichen“, vorher „At the ice ponds“; „über Am
  Kaisermühlendamm“, `_PREPOSITION_NAME_RE`); am Satz-, Feld- oder
  Listenanfang („Am Samstag …“, „Zeitraum: Am 1. November“) bleibt die
  Präposition übersetzbar, ebenso vor einem Namen auf -straße/-gasse. Ein
  per Bindestrich vorangestelltes Großwort gehört zum Namen dahinter
  („Unter-Meidlinger Straße“, vorher „Under-Meidlinger Straße“;
  „Neu-Leopoldau“, `_absorb_hyphen_prefixes`, letzter Durchgang); vor einer
  Linie („U6-Station“) nicht.
  Seit dem KI-Wächter vom 02.11. (Feed-Stand vom 30.10.) auch die zweite
  Hälfte eines Haltestellenpaars mit Schrägstrich: WL schrieb „Betrieb ab
  Parlament/ Volkstheter“ (Linie 2), das Verzeichnis kannte „Parlament“,
  nicht den Tippfehler, und der englische Text las „service from Parlament/
  Folktheter“. Ein großgeschriebenes Wort, das per Schrägstrich (mit oder
  ohne Leerzeichen) an einem geschützten Namen hängt, gehört zu diesem
  Haltestellennamen und bleibt, wie die Quelle es schreibt, Tippfehler
  eingeschlossen („Laxenburger/Gudrunstraße“, „Währinger Str./ Volksoper“;
  `_shield_slash_partners`, nach dem Bindestrich-Durchgang). Das gilt nur für
  ein einzelnes Wort am äußeren Ende des Paars: Geht der Name dahinter
  weiter („Hauptbahnhof/Sankt Marx“) oder steht davor ein weiteres Namenswort
  („Wien Spittelau Bahnhst/Wien Mitte-Landstraße Bahnhof“), bleibt das Wort
  beim Modell. Eine erste, breitere Fassung schützte dort „Sankt“ und
  „Bahnhst“ allein, und das echte Modell schrieb „between Praterstern and
  Hauptbahnhof/Sankt is Marx closed“ und „Wien Mitte-Landstraße Train
  Station“. Neben einer Linie oder Marke („U2/U3“, „ÖBB/Westbahn“) gilt die
  Regel nicht. Sie ist die Stellung im Text, keine Wortliste; über alle
  11.222 Quelltexte seit Juli ändert sie die Modelleingabe von acht (vier
  Meldungen, je Titel und Text), jedes Mal an einer Haltestelle oder Straße;
  das echte Modell übersetzt sieben davon wie vorher, die achte ist die
  Linie 2 mit „Volkstheter“.
  Seit dem KI-Wächter vom 01.11. auch Haltestellennamen in gebeugter Form:
  WL schrieb „Weiterfahrt über die Linie 37 bis Hohen Warte“ (Linie 38,
  31.10.), das Verzeichnis kennt „Hohe Warte“, und der englische Text las
  „Continue via line 37 to High Wait“. Vor dem Maskieren
  bringt `_normalise_for_translation` einen solchen Namen in die Form des
  Verzeichnisses (`_station_base_forms`): Beginnt ein Name mit einem Wort auf
  -e, -er oder -es („Hohe Warte“, „Hoher Markt“, „Altes Landgut“), steht die
  schwache Form auf -en („Hohen Warte“, „Hohen Markt“, „Alten Landgut“) für
  ihn, außer das Verzeichnis kennt diese Form als eigenen Namen. Die Regel
  ist die Grammatik, keine Wortliste; Ortsadjektive („Döblinger
  Hauptstraße“) bekommen eine Form, die kein Text schreibt. Der englische
  Text nennt den Namen wie am Schild („to Hohe Warte“, mit dem echten Modell
  geprüft), der deutsche Feed behält WLs Wortlaut. In 14.447 Quelltexten
  seit Juli änderte die Regel nur die vier mit „Hohen Warte“.
  Seit dem KI-Wächter vom 03.11. (Feed-Stand vom 02.11. 14:30) kennt jeder
  Namensdurchgang alle lateinischen Buchstaben, nicht nur die deutschen: WL
  schrieb „Grund: Verkehrsstörung im Bereich Biróstraße 17“ (Linie 17A), das
  „ó“ beendete den Namen vor dem Suffix, und der englische Text las „in the
  area of Biró Street 17“. Die Namensmuster in `entities`, `masking` und
  `placeholders` stehen weiter in deutscher Schreibweise (`[A-ZÄÖÜ]`,
  `[a-zäöüß]`); `latin_names` (`src/utils/name_letters.py`) weitet sie beim
  Kompilieren auf Basic Latin und U+00C0 bis U+024F („Bertégasse“,
  „Esterházygasse“, „Dvořákgasse“, „Győr“). Dieselbe Regel gilt für WLs
  Adressmaske vor der Linienerkennung (`ADDRESS_NO_RE`), wo die Hausnummer
  einer solchen Straße sonst als Linie galt („Biróstraße 17“ → Linie 17).
  In 23.302 Texten aller 17.035 Stände des deutschen Feeds änderte die
  Regel die Modelleingabe von sechs (Biróstraße, Bertégasse,
  Fertöszentmiklós), jedes Mal nur den Namen; das echte Modell schreibt jetzt „Biróstraße 17“ und
  übersetzt die übrigen wie vorher.
  Seit dem KI-Wächter vom 06.11. auch WLs „Bahnhof“-Namen ausgeschrieben:
  Das Verzeichnis kürzt „Wien Bhf. Meidling (WL)“, „Wien Bhf. Hütteldorf
  (WL)“, „Wien Bhf. Meidling, Schedifkaplatz (WL)“ (zehn Namen), WLs
  Hinweise schreiben „Haltestellenverlegung der Linie 15A in Richtung
  Bahnhof Meidling S U, Schedifkaplatz“ (05.11.). Geschützt war nur
  „Meidling“, und der englische Text las „Station Meidling“. Zu jedem
  „Bhf. X“ kennt der Namensdurchgang jetzt „Bahnhof X“ und „Bhf X“
  (`_station_written_out_forms`), längste Form zuerst, sodass „Bahnhof
  Meidling, Schedifkaplatz“ vor „Meidling“ greift. Ein „Bahnhof“ vor einer
  Haltestelle, die das Verzeichnis ohne ihn führt („Bahnhof Heiligenstadt“),
  bleibt Fließtext und wird übersetzt; der deutsche Feed ändert sich nicht
  (`tests/test_station_written_out_names.py`).
  Seit 08.12.2026 (KI-Wächter, Issue #2255: „11A Station Heiligenstadt –
  Sturgasse“) schreibt der Feed jede Station, die WLs Haltestellenverzeichnis
  als „Bhf. X“ führt und WLs Fahrplandaten als „X“, in beiden Feeds „X“:
  aus „Bahnhof Heiligenstadt“, „Bhf. Meidling“, „Bahnhof Hütteldorf S U“
  wird „Heiligenstadt“, „Meidling“, „Hütteldorf“, auch in HTML-Hinweisen
  („H&uuml;tteldorf“), schon beim Lesen des WL-Caches
  (`src/feed_build/wl_station_names.py`, aus `_post_filter_wl`).
  Betreiberentscheidung 2026-12-08: „Namen werden nicht übersetzt“, „Nutze
  die offiziellen Namen aus dem Stationsverzeichnis“, Karten „Heiligenstadt
  (Fahrplandaten)“ und „Ja, für alle neun“. Betriebsbahnhöfe („Bahnhof
  Hernals“) und Straßen („Bahnhofstraße“) bleiben, wie WL sie schreibt.
  Seit 24.12.2026 (KI-Wächter, Issue #2277: „Betrieb nur bis Bhf.
  Favoriten“ → „Service only to Bhf. Favorites“) sind auch die
  Betriebsbahnhöfe geschützt. Das Verzeichnis führt sie als „Betriebshof
  Favoriten“, die Ticker schreiben „Bhf. Favoriten“ oder „Betriebsbahnhof
  Hernals“ (02.12.: „operating station Hernals“), darum kannte kein
  Durchgang diese Namen. Das Wort hinter „Bhf.“ und „Betriebsbahnhof“ ist
  jetzt der Name der Station, wie das Wort hinter „Richtung“ der Name der
  Richtung ist (`_STATION_NOUN_NAME_RE` neben `_DIRECTION_NAME_RE`, mit
  derselben Liste von Wörtern, die keine Namen sind), und das Stationswort
  gehört dazu (`_HYPHEN_PREFIX_RE`): Das Modell bekommt „Bhf. Favoriten“ als
  einen Namen. In 23.301 Texten aller Quellen seit Mai steht hinter jedem
  „Bhf.“ ein Name. Ein ausgeschriebenes „Bahnhof“ bleibt Fließtext und wird
  übersetzt. Der Name dahinter ist geschützt, wenn ein Wort der Strecke
  davor steht („bis“, „ab“, „nach“, „zum“, „zwischen“, „Richtung“ …):
  „Weiterfahrt bis Bahnhof Rudolfsheim“ → „Continue to Rudolfsheim station“.
  Sonst ist das nächste Wort oft kein Name: ÖBB stellt ihn voran („in
  Tullnerfeld Bahnhof Zugfahrten“), und „am Bahnhof“ steht auch allein.
  „Favoriten“ selbst ist als einziger der zehn Namen ein gewöhnliches Wort
  und zählt darum überall als Ortsname („Verteilerkreis Favoriten“).
  Tests: `tests/test_en_waechter_2277.py`.
  Seit dem KI-Wächter vom 08.11. auch WLs eigene zweiteilige
  Haltestellennamen (Ort und Haltestelle, `wl_stops` im Verzeichnis):
  „Laaer Berg, Kurpark Nordosteingang“, „Atzgersdorf, Friedhof“, „Liesing,
  Feuerwache“. Das Verzeichnis führt den Eintrag unter einem anderen Namen
  („Wien Kurpark Nordosteingang (WL)“), geschützt war nur der Ort, und der
  englische Feed las „Stop relocation of line 68A towards Laaer Berg,
  northeast entrance“. Eine Richtung darf vorn Wörter der Haltestelle
  weglassen („Laaer Berg, Nordosteingang“); diese Kurzform greift nur hinter
  „Laaer Berg, “ (`_wl_stop_names`, 79 bisher ungeschützte Namen von
  Wiener Einträgen). In 6.136 Texten des deutschen Feeds seit Juli ändert
  sich die Modelleingabe von 68, fast immer nur so, dass zwei schon
  geschützte Teile ein Platzhalter werden; der echte Build des Stands vom
  08.11. 14:01 mit dem echten Modell ändert nur den 68A-Namen. Epoche 32
  (`tests/test_wl_stop_names_masking.py`).
  Seit dem KI-Wächter vom 29.12. (Issue #2285) auch WLs einteilige
  Haltestellennamen, in der Form, in der der Feed sie zeigt (ohne „S“ und
  „U“). Das Verzeichnis führt die Haltestelle „Maurer Lange Gasse“ unter
  „Wien Valentingasse (WL)“; geschützt war nur „Lange Gasse“, eine andere
  Haltestelle, und der englische Feed las „redirected via the Lange Gasse and
  Rodauner Straße masons“ (60A). Ebenso „Messe“ (vorher „fair“),
  „Verbindungsbahn“ („connection line“) und die 38 WL-Haltestellen außerhalb
  Wiens. Keine Namen in diesem Sinn sind ein Steig oder Tor mit Ziffer, zwei
  Namen mit Schrägstrich und „Bahnhof X“, das übersetzbar bleibt
  (Betreiberentscheidung 2026-10-16). Ein Adjektiv vor einem Straßennamen
  gehört zu ihm, auch wenn das Verzeichnis den Rest als Haltestelle kennt
  („Große Pfarrgasse“, vorher „Large Pfarrgasse“; „Alte Laaer Straße“). Vor
  einem bloßen Straßenwort zählt es nur, wo die Schreibung einen Namen zeigt,
  also großgeschrieben mitten im Satz oder mit Hausnummer: „im Bereich Breite
  Gasse 12“ (vorher „Width alley 12“); „Große Straße gesperrt“ bleibt
  übersetzbar (`_ADJECTIVE_STREET_RE`). Der englische Text setzt vor solche
  Namen keinen Artikel. Gemessen an 23.554 gespeicherten Texten aller Quellen
  und den 7.044 amtlichen Straßennamen Wiens. Epoche 41
  (`tests/test_wl_stop_names_masking.py`, `tests/test_street_name_masking.py`).
  Seit 2026-12-30 auch direkt vor der Kürzung: Steht ein solches Adjektiv
  großgeschrieben mitten im Satz vor „…“, ist es der Anfang eines
  abgeschnittenen Namens („Linie 1: Umleitung zwischen Hintere …“ für die
  Hintere Zollamtsstraße, vorher „diversion between rear …“, Silvesterlauf am
  31.12.). Epoche 43 (`tests/test_en_silvesterlauf_2026_12_30.py`).
  Werden nach dem Modelllauf **wortgleich** zurückgesetzt. Ein Datum wird
  **vor** den Linienkennungen maskiert: sonst wäre nur sein Tag ein
  Platzhalter, der am Punkt klebt, und das Modell verliert den Punkt
  (`on 2709.2026`, 2026-09-24).
* `XGLO<nonce>X<n>X` — **Glossar-Treffer**. Werden durch die *englische*
  Entsprechung ersetzt; die Auswahl ist nach `(source, category)` geschichtet
  (`_GLOSSARY_ADJECTIVES`, `_GLOSSARY_BASE`, `_GLOSSARY_BY_SOURCE`,
  `_GLOSSARY_BY_CATEGORY`, aufgelöst von `_resolve_glossary`), damit
  betreiberspezifisches Vokabular nur bei Items dieses Betreibers greift. Die
  Tabellen (samt `_FIELD_LABEL_EN`)
  stehen seit 2026-10-15 als reine Daten in `src/feed/glossary.py`, WLs und
  ÖBBs ganze Wendungen seit 2026-12-29 in `src/feed/glossary_phrases.py`;
  `src/build_feed.py` und die Teile `placeholders`, `en_repairs` und
  `pretranslate` unter `src/feed_build/` importieren sie unter denselben
  Namen, die Funktionen, die sie anwenden, stehen seit 2026-11-03 in diesen
  Teilen (§1, „Eine Feed-Kette, ein Modul“).
  Steht der Begriff hinter dem Bindestrich einer deutschen Zusammensetzung
  („ÖBB-Bauarbeiten“, „S-Bahn-Sperre“, „U4-Ersatzverkehr“), ist er seit
  2026-12-22 im Englischen ein eigenes Wort: „ÖBB construction works“
  (`_COMPOUND_HYPHEN_RE`). Vorher blieb der Bindestrich stehen, weil nur der
  Begriff ersetzt wird („80A: ÖBB-construction works“, im EN-Feed seit
  20.10.). Die Regel greift beim Rückersetzen, also hinter dem Modell: Stand
  das Leerzeichen schon davor, las das Modell den Namen als Prosa
  („Westbahn-Sperre“ wurde „West Railway closure“). Eine Spanne behält ihren
  Bindestrich: „Nr. 5-Nr. 7“, „Gleis 1-Gleis 2“, „20:00-Betriebsschluss“.
  Dort endet das Englische hinter dem Strich nicht mit seinem Hauptwort
  („No.“, „track 2“, „end of service“). Wo das Modell die zweite Hälfte
  übersetzt, schreibt es selbst zwei Wörter („S80-Züge“ → „S80 trains“).
  Zwei Eigenschaftswörter der WL-Ursachen liest das Modell falsch, sobald
  ihr Hauptwort fehlt oder nicht im Glossar steht: „Schadhaftes“ als
  „Harmful“, „Fremder“ als „foreign“. Die Kürzung auf 180 Zeichen trennt sie
  an der Wortgrenze vom Hauptwort („Grund: Schadhaftes …“, 13 Feedtexte
  seit Mai). Seit 2026-12-29 stehen sie in einer eigenen Tabelle
  (`_GLOSSARY_ADJECTIVES`): „schadhaft“ in jeder Endung vor jedem Hauptwort
  „defective“, „Fremder …“ nur an der Kürzung „third-party …“, denn ohne sie
  ist es eine Person („Fremder im Gleis“). Nicht im Grundglossar, weil
  `wl_causes` daraus liest, welche Ursachen WLs Anzeige kürzen kann:
  „Schadhaftes“ ist dort der Anfang von „Schadhaftes Fahrzeug“, keine zweite
  Ursache. Der deutsche Text bleibt nach Wörtern gekürzt
  (Betreiberentscheidung vom 05.11.2026). Epoche 42
  (`tests/test_disruption_vocabulary.py`).
  „polizeilich gesperrt“ ist ein Verb („closed by the police“, mit „wird“
  und den Modalverben wie „gesperrt“ selbst, `_GLOSSED_PARTICIPLE` in
  `src/feed_build/pretranslate.py`), aus demselben Grund in
  `_GLOSSARY_ADJECTIVES`: Im Grundglossar hätte „Polizei…“ an WLs gekürzter
  Anzeige nicht mehr „Polizeieinsatz“ geheißen. Vorher blieb „polizeilich“ dem Modell,
  und der englische Feed las am 30.12. „Due to holding the New Year's Eve
  run, Ringstraße police is closed.“ Von 7.602 gespeicherten Texten (Feed
  seit September, WL-Rohtexte seit Oktober) gehen nur drei anders ans
  Modell: dieser, sein Rohtext und der Rohtext der Polizeiübung vom 23.11.,
  den der Feed vor „polizeilich“ abschnitt. Epoche 43.

Die Reihenfolge ist kein Zufall: **Glossar zuerst, Entitäten danach.** Nach
dem Glossar-Durchlauf stehen dort `XGLO…`-Platzhalter, die der Entity-Masker
als undurchsichtige Eigennamen sieht und in Ruhe lässt. Umgekehrt würde das
Glossar in bereits maskiertem Text nach deutschen Wörtern suchen, die nicht
mehr da sind.

Beide tragen einen **prozess-zufälligen Nonce** (`_PLACEHOLDER_NONCE`). Ohne
ihn könnte ein Quelltext, der selbst `XENT0X` enthält, die Rückersetzung
kapern oder zerstören. Das Format ist alphanumerisch und beginnt mit einem
Buchstaben, weil der SentencePiece-Tokenizer sonst dazu neigt, es zu zerlegen.
Jede Nonce, die des Laufs wie die des zweiten Versuchs, zieht
`_placeholder_nonce`: 16 Hex-Zeichen, neu gezogen, bis keine sechs Ziffern und
keine sechs Buchstaben aufeinander folgen (seit 2026-10-25). So trägt jedes
Bruchstück ab sechs Zeichen eine Ziffer und einen Buchstaben, und die
Nachkontrolle erkennt es als Nonce-Rest (siehe unten). Vorher kam etwa jede
1 800. Ziehung nur aus Ziffern; verlor das Modell im zweiten Versuch Präfix
und Index eines Platzhalters, blieb eine nackte Zahl stehen, die keine Regel
sah.

Die Nummer `<n>` der Entitäten zählt je Text fortlaufend und wird nie zweimal
vergeben (seit 2026-12-24). Vorher war sie die Größe der Zuordnung, und die
schrumpft, wenn ein Vorwort in seinen Namen wandert („Wien Kunkegasse“ löst
„Kunkegasse“ ab). Der nächste Name bekam dann eine vergebene Nummer, und der
englische Text hätte ihn an beiden Stellen gezeigt. In 23.301 Texten seit Mai
kam das nicht vor (`tests/test_entity_masking_properties.py`).

**Das Modell sieht die Platzhalter ohne Nonce (seit 2026-10-06).** Der erste
Durchlauf zeigt dem Modell `XENT3X` und `XGLO0X` (`_to_short_placeholders`),
die Antwort wird vor jeder Prüfung auf die Nonce des Laufs zurückgesetzt
(`_from_short_placeholders`). Mit Nonce ist ein Platzhalter rund zehn
SentencePiece-Stücke Zufalls-Hex, und WLs kurze Texte bestehen fast nur aus
Platzhaltern („XGLO…X0X der Linien XENT…X1X in Richtung XENT…X0X U bzw.
XENT…X2X XENT…X3X“). Gemessen mit dem echten Modell in GitHub Actions über
alle 814 verschiedenen Modell-Eingaben des Feeds seit 01.07.2026: unter einer
zufälligen Nonce verstümmelte oder verlor das Modell in 167 Durchläufen einen
Platzhalter (20,5 %), in der Kurzform in 8 (1,0 %). Über die 243 Eingaben ab
20.09. mit je vier Nonces scheiterten 227 von 972 Durchläufen, in der
Kurzform keiner. Jeder Text, der in beiden Durchläufen scheiterte, stand für
einen Lauf deutsch im EN-Feed, seit 04.10. neun Meldungen, zuletzt 66A/N66 am
06.10. um 17:23 (Log: Rest-Platzhalter unter beiden Nonces). Der Wortlaut
bleibt sonst gleichwertig; nur „in Richtung X … umgeleitet“ kam öfter als
„redirected to X“ zurück und wird danach zu „redirected towards X“
(`_redirected_towards`, ein Glossar-Eintrag für „in Richtung“ machte es in der
Probe schlechter). Der Schutz der Nonce bleibt: Masken, Zuordnung und
Rückersetzung tragen sie weiter, und ein Quelltext, der die Kurzform selbst
enthält (`_has_short_placeholder_shape`, ohne Rücksicht auf Groß- und
Kleinschreibung), geht wie bisher unter der Nonce ans Modell.

### Nachkontrollen

Nach dem Modelllauf wird nicht blind vertraut:

* `_normalise_placeholder_debris` repariert Platzhalter, die das Modell
  verdoppelt hat (`X4XX` → `X4X`), und seit 2026-10-01 auch einen
  wiederholten eigenen Index (`X0X0X` → `X0X`). Der hatte vom 30.09. bis
  01.10. „Wien Franz-Josefs-Bahnhof0X“ und „service obstruction0X“ in den
  EN-Feed gebracht, an keinem Wächter vorbei sichtbar.
* Seit 2026-10-02 auch ein `X`, das das Modell **vor** einen Platzhalter
  setzt (`_PLACEHOLDER_LEADING_X_RE`): Es wird zum Leerzeichen, das es
  ersetzt hat. Es hatte „WipplingerstrX39; service fromXAugasse“ auf Platz 2
  des EN-Feeds gebracht; Epoche 19 räumt den Cache.
* Beide Reparaturen können ein `X` des Modells nicht von einem `X` der
  Quelle unterscheiden. Seit 2026-11-11 übergibt die Maskierung deshalb ein
  großes `X`, das in der Quelle direkt an einem geschützten Zeichen oder
  Namen klebt, diesem Platzhalter („REX→Wien“: der Platzhalter steht für
  „X→“, `_absorb_glued_x`, letzter Durchgang, Muster `_GLUED_X_RE` aus den
  beiden Reparaturmustern gebaut). Vorher wurde daraus „RE →Wien“, und „→X“
  verlor das `X`. Damit gilt `unmask(mask(x)) == x` wieder für jeden Text,
  und die Reparaturen finden im maskierten Text nichts. Weil der Platzhalter
  jetzt ein Wortzeichen trägt, zählt er für
  `_entities_dropped_by_translation`: Lässt das Modell ihn fallen, bleibt
  die Meldung deutsch.
* `_entities_dropped_by_translation` verwirft die Übersetzung, wenn das
  Modell eine wortgleiche Entität **verloren** hat — lieber deutsch als eine
  englische Meldung, in der eine Haltestelle fehlt.
* `_fix_glossary_articles` gleicht `a`/`an` an das Wort an, das das Glossar
  eingesetzt hat. Das Modell macht dabei nichts falsch: es sah den
  Platzhalter, nicht das Ergebnis.
* **„über“ vor einem Weg heißt „via“ (seit 2026-12-28).** Für „Umleitung
  über Linie 9“ schreibt das Modell mal „via“, mal „over“, je nach Text. „over“
  heißt, dass etwas darüber liegt oder fährt. Von 309 verschiedenen Texten
  mit einer solchen Stelle, die der EN-Feed seit Mai gezeigt hat, trugen 103
  „over“ („diversion over lines 9 and 42“). `_route_via` macht daraus „via“,
  wo der deutsche Text einen Weg nennt: Hinter „über“ steht ein geschützter
  Name, eine Linie, eine Strecke oder ein Wort, das das Modell unverändert
  übernommen hat („O“, „A23“, „Kai“), und dasselbe steht englisch hinter
  „over“. Ein Wort, das es übersetzt hat, ist kein Name („über das
  Wochenende“ → „over the weekend“). Das „over“ des Modells bleibt auch in
  diesen Fällen:
  * „über der …“ und „über … hinaus“;
  * eine einzelne Zahl, denn sie kann eine Menge sein („über 20 Minuten“).
    Bloße Liniennummern schreibt WL nur in Reihen („über 9 und 42“);
  * vier Monate, der Advent und Halloween, die in beiden Sprachen gleich
    heißen;
  * eine Brücke („die Brücke über die Triester Straße“). Hinter einem Wort
    der Strecke gehört ihr Name zum Weg („ab Marienbrücke über Linie 1“).

  Gemessen am 28.12. mit dem echten Modell an 1.692 Antworten auf
  gespeicherte Texte: 373 geändert, jede nennt einen Weg
  (`tests/test_en_route_via.py`).
* `_capitalise_sentence_start` hebt den ersten Buchstaben von Titelrumpf
  und Beschreibung an: Glossar-Substantive sind klein, weil sie auch
  mitten im Satz stehen; am Satzanfang liest sich das als Tippfehler.
* `_capitalise_glossary_after_stop` tut dasselbe für einen Glossar-Begriff,
  der mitten im Text einen Satz beginnt („track 2. Expected duration:
  10:10“, Audit vom 25.09., A.4). Nur Glossar-Werte, nie nach einer
  Abkürzung („Hauptstr. opp 197“, „ca.“, „approx.“). Wirkt beim Rendern,
  also auch auf gecachte Werte, ohne Epochensprung.
* Ein gecachter EN-Wert wird vor dem Ausliefern geprüft
  (`_cached_translation_defect`): ein Rest-Platzhalter oder ein Datum des
  deutschen Quelltexts, das im Englischen fehlt, macht den Treffer zum
  Miss — gezielt für dieses Feld, ohne Epochensprung. Seit 2026-10-02 zählt
  auch ein Rest, den die Rückersetzung hinterlassen hat
  (`_CACHED_DEBRIS_RE`): ein `X` oder ein Index, der an einem Wort klebt
  („Bahnhof0X“, „accidentX“, „Line 18X“), oder ein verstümmeltes Präfix
  („XGLAB…X0X“), sofern der deutsche Text das Wort nicht selbst enthält.
  Die Reparatur vom 01.10. griff nur für neue Übersetzungen; am 02.10.
  zeigte der EN-Feed noch „Wien Franz-Josefs-Bahnhof0X“ aus dem Cache, der
  44 solche Felder hielt.
* Übrig gebliebene Platzhalter (`_RESIDUAL_PLACEHOLDER_RE`) lassen das Feld
  scheitern — und damit das Item deutsch bleiben. Das schließt eine
  Platzhalter-Form ein, der das Modell das führende `X` genommen hat
  (`ENT<nonce>X4X` statt `XENT<nonce>X4X`) — beobachtet, als zwei
  Platzhalter ohne Leerzeichen an einem Bindestrich aneinanderstießen
  (`_LINE_ENTITY_RE` maskiert auch bloße Hausnummern als Linienkennung).
  Verankert auf der Form der Nonce selbst (8–32 Hex-Zeichen), nicht auf dem
  laxeren Muster der `XENT`/`XGLO`-Varianten — ein nacktes `ENT`/`GLO` ist
  sonst ein gewöhnliches Wortfragment.
* **Zusammengeklebte Platzhalter bekommen ihr Leerzeichen zurück (seit
  2026-10-16).** Unter einer Zufalls-Nonce ließ das Modell das Leerzeichen
  zwischen zwei Platzhaltern weg, und der Satz kam als „the trains of line
  U6do not stop at“ oder „line 13Adoes not stop atNeubaugasse“ heraus
  (EN-Probe vom 16.10.). `_respace_glued_placeholders` setzt es wieder
  ein, wo der maskierte Quelltext die beiden Platzhalter getrennt hatte;
  stehen sie dort zusammen („47–51“ sind drei Platzhalter in Folge),
  bleibt es so.
* **Eine Regel für frische Übersetzung und Cache (seit 2026-10-10).**
  Jeder Modelldurchlauf wird mit derselben Prüfung beurteilt wie ein
  gecachter Wert (`_leftover_placeholder`: `_RESIDUAL_PLACEHOLDER_RE` plus
  `_CACHED_DEBRIS_RE` gegen den deutschen Text). Vorher sah der Durchlauf
  nur `_RESIDUAL_PLACEHOLDER_RE`: Verlor das Modell das Präfix eines
  Glossar-Platzhalters (`XGLO`), blieb ein Rest stehen, den kein Muster
  kannte und den auch `_entities_dropped_by_translation` nicht zählt (es
  zählt nur `XENT`). So ein Wert wurde veröffentlicht, gecacht und erst
  im nächsten Lauf vom Cache verworfen. Das galt in beiden Versuchen, in
  der Kurzform („NordGLO0X“, „XGLO0“) wie unter der Nonce
  („Nord8d74459316abX5X“, „Nord8d74459316ab“). `_CACHED_DEBRIS_RE` kennt
  dafür zwei weitere Formen: Präfix-Buchstaben, die am Index kleben
  (`ent`/`glo` vor einer Ziffer), und ein Nonce-Rest (mindestens sechs
  kleine Hex-Zeichen mit Ziffer und Buchstabe). Ein intakter Platzhalter,
  den der Quelltext nicht hat (verschobener Index), lässt den Durchlauf
  ebenfalls scheitern, statt beim Demaskieren still ein Wort zu löschen.
  Jeder erkannte Rest nimmt den Weg jedes verstümmelten Platzhalters:
  zweiter Versuch, danach bleibt das Feld deutsch. Replay: In den 3 003
  vom Juli bis 08.10. veröffentlichten DE/EN-Paaren und den 5 151
  gecachten EN-Feldern vom 10.10. findet die neue Regel genau die Werte,
  die der Cache schon verwarf (27 bzw. 42, kein Wort fälschlich); 24 der
  27 veröffentlichten hätte der Durchlauf schon abgewiesen, der letzte
  stand am 30.09. im Feed. Der Live-Feed vom 10.10. ändert sich nicht.
* **Zweiter Versuch mit frischer Nonce (seit 2026-09-27, Audit A.5).**
  Scheitert ein Feld an einem verstümmelten oder verlorenen Platzhalter,
  läuft das Modell noch einmal, diesmal unter einer frisch gewürfelten
  Nonce (`_model_pass`). Seit 2026-10-06 ist das der Versuch nach der
  Kurzform, also eine andere Zerlegung jedes Platzhalters. Vor der Kurzform
  hing das Scheitern an der Nonce, und eine schlechte Nonce traf mehrere
  Texte eines Laufs: Am 26.09. um 17:01 scheiterten so drei
  Zusammenfassungen, darunter WLs Standardsatz, den andere Läufe übersetzt
  hatten. Die frische
  Nonce sieht nur das Modell: Masken und Zuordnung behalten die Nonce des
  Laufs, und intakte Platzhalter der Antwort werden zurückgesetzt, bevor
  geprüft und demaskiert wird. Ein Fehler der Pipeline selbst löst keinen
  zweiten Versuch aus. Nach zwei gescheiterten Durchläufen bleibt das Feld
  deutsch wie bisher. Die Logzeilen nennen die Nonce jedes Durchlaufs,
  `<kurz>` für die Kurzform.

### Betrieb

Das Übersetzungsmodell wird **lazy** geladen
(`_get_translation_pipeline`), damit CLI-Kommandos ohne Übersetzungsbedarf
kein PyTorch anfassen.

Seit 2026-11-01 ruft der Feed das Marian-Modell direkt auf
(`_MarianTranslator`: Tokenizer, `generate`, Dekodieren), nicht mehr über
`pipeline("translation_de_to_en")`. `transformers` 5 hat diese Aufgabe
entfernt (Dependabot #2114: Mit 5.22.1 lud die Pipeline nicht mehr, der
EN-Feed wäre still auf Deutsch zurückgefallen). Der direkte Aufruf liefert
für alle 792 Modelleingaben der 3.003 EN-Texte seit Juli dieselbe Ausgabe
wie die Pipeline unter 4.57.6, Zeichen für Zeichen. Deshalb bleibt die
Epoche des Übersetzungs-Caches. Die Parameter (`num_beams` 4,
`max_length` 512) kommen aus `generation_config.json` der festen Revision;
`transformers` 5 liest sie nur noch dort.

Jeder Build, der das Modell braucht, schreibt nach
`data/translation_status.json`, ob es geladen wurde
(`_record_translation_status`). Der Health check zeigt das als Punkt
„Übersetzung“: Ein gescheiterter Build ist ein Hinweis, ab dem zweiten in
Folge wird der Punkt rot (Betreiberentscheidung 2026-11-01, „Ja, Umstieg
bauen“). Bis dahin stand ein Ladefehler nur als WARNING im Log; der Check
„build“ am PR und die Tests blieben grün.

Die Logzeile des Ladens nennt seit 2026-10-01 den Commit der geladenen
Modell-Revision (`_model_revision`). Anlass war CVE-2026-80047:
`transformers` 4.49 bis 5.8.1 schreibt bei jedem `from_pretrained` eine
`custom_generate/generate.py` aus dem Modell-Repository in den Cache, bevor
`trust_remote_code` geprüft wird. Mit `transformers` 5.22.1 ist das behoben;
`pip-audit` läuft seit 2026-11-01 ohne Ausnahme für `transformers`. Der Feed
lädt das Modell weiter in einer festen Revision
(`_TRANSLATION_MODEL_REVISION`). Ein späterer Push in das Repository erreicht
den Build nicht, die Übersetzungen bleiben gleich. Wer auf andere Gewichte
wechselt, ändert die Konstante und erhöht die Epoche.

Seit 2026-12-22 ist das der Commit `6f6b23ef` statt `1a922f3b`, der Revision,
die der Update-Zyklus am 2026-10-01 um 17:01 geloggt hatte. Deren Gewichte
liegen für PyTorch nur in einer `pytorch_model.bin` von 2020. Das liest torch
seit 2.16.0 (17.12.2026) nicht mehr, und die Workflows installierten damals
immer das neueste torch: `build-feed.yml` bei jedem Lauf, `update-cycle.yml`
beim nächsten Neuaufbau seines venv. Der EN-Feed wäre dann auf Deutsch
zurückgefallen. `6f6b23ef` ist der direkte Nachfolger von Hugging Faces
Konvertierungsbot (Pull Request 6 des Modell-Repositorys) und enthält
dieselben Gewichte als `model.safetensors`; `use_safetensors=True` lässt kein
anderes Format mehr zu. Alle 259 Tensoren sind bitgleich, jede andere Datei
ist dieselbe, und 700 Feed-Texte seit 20.11. lauten mit torch 2.15.0 und
`1a922f3b` Zeichen für Zeichen wie mit torch 2.16.0 und `6f6b23ef`. Deshalb
bleibt die Epoche.

`torch` steht **absichtlich nicht** in `requirements.txt` — es ist ein
mehrere hundert MB schweres Backend, das nur der EN-Pfad braucht, und kommt
als CPU-Ausgabe vom PyTorch-Index. Seit 2026-12-23 (Code-Audit 2026-12-22,
Fund D; Betreiberentscheidung) steht es mit fester Version und Prüfsumme in
einer eigenen Lock-Datei, `requirements-torch.txt` (`torch==2.16.0+cpu`,
Index `https://download.pytorch.org/whl/cpu`). Alle drei feed-schreibenden
Workflows installieren sie mit `pip install --require-hashes --no-deps -r
requirements-torch.txt` vor `requirements.txt`, das die Abhängigkeiten von
torch mit festhält, auf zwei verschiedenen Wegen:

* `build-feed.yml` und `manual-full-refresh.yml` als eigener Schritt
  *Install PyTorch (CPU-only)*,
* `update-cycle.yml` innerhalb des gecachten venv — der Cache-Schlüssel dort
  bezieht beide Lock-Dateien und die Workflow-Datei bewusst mit ein, weil ein
  früherer Schlüssel die `torch`-Zeile nicht abdeckte und der EN-Feed nach
  einem Cache-Treffer ohne Backend dastand. Fehlt torch im venv trotzdem,
  installiert `scripts/cycle/ensure_torch.sh` es aus derselben Datei nach.

Bis 2026-12-23 nahm `build-feed.yml` bei jedem Lauf das neueste torch, und
das venv von `update-cycle.yml` behielt das seines letzten Neuaufbaus; so
erreichte torch 2.16.0 einen Build, ohne dass ein Pull Request es geprüft
hatte. Eine neue Version kommt jetzt nur über einen Pull Request, in dem
`lock-check.yml` das Modell mit ihr lädt und drei Feed-Sätze übersetzt
([Entwicklung, Teil 4](development-teil-4.md), „Lock-Dateien“).

Alle drei cachen zusätzlich den Hugging-Face-Hub, damit das Modell nicht bei
jedem Lauf neu geladen wird. Ist die Pipeline nicht verfügbar, liefert
`_get_translation_pipeline` `None`, jedes Feld scheitert, und der EN-Feed
enthält deutsche Items — sichtbar, aber nicht kaputt.

---

## 9. Querverweise

Die laufende Audit- und Refactoring-Historie liegt in den Tagesdateien
unter `changelog/` (Übersicht: `CHANGELOG.md`) und unter
`docs/archive/audits/` (abgeschlossene Audit-Berichte). Architektur-
relevante Änderungen sollten zusätzlich diese Karte und gegebenenfalls
das jeweilige Mermaid-Diagramm aktualisieren.

**Sicherheitsmechanismen** sind bewusst über mehrere Dokumente verteilt –
diese Karte beschreibt nur die laufzeit-architektonischen Schichten:

* `request_safe`-SSRF-Abwehr (DNS-Rebinding-Schutz, Host-Pinning,
  privater-Adressraum-Block): § 2 in diesem Dokument.
* Resilienz-Stack (Circuit-Breaker, Retry, Soft-Fail auf Caches): § 3.
* Path-Guard (`ALLOWED_ROOTS` auf `docs/`/`data/`/`log/`), atomare
  Schreiboperationen (`atomic_write`) und der **Secret-Scanner**
  (`src/utils/secret_scanner.py`, im CI- und pre-commit-Lauf) sind als
  Entwicklungs-/CI-Werkzeuge in [`development.md`](development.md)
  dokumentiert.
* Eine konsolidierte Gesamtübersicht steht in [`AGENTS.md`](https://github.com/Origamihase/wien-oepnv/blob/main/AGENTS.md);
  die Meldewege für Schwachstellen in [`SECURITY.md`](https://github.com/Origamihase/wien-oepnv/blob/main/SECURITY.md).

---

Weiter in [Teil 15](architecture-teil-15.md).

"""ÖPNV glossary, part two: whole phrases of the operators' texts for the English feed.

Pure data like :mod:`src.feed.glossary`, which joins this table to its base
(``_GLOSSARY_BASE``) in the old place and order. Moved out of it unchanged on
2026-12-29, when an entry had to go into the file at its 700-line limit
(``docs/modularisierung.md``). Words and causes stay there; what an operator
writes as a phrase ("Züge halten in Schleife", "wird kurzgeführt") goes here.

Changing an entry changes the EN feed: bump ``_TRANSLATION_CACHE_EPOCH`` in
``src/feed_build/translation_epoch.py`` in the same PR.
"""

from __future__ import annotations

__all__ = ["_GLOSSARY_PHRASES"]

_GLOSSARY_PHRASES: dict[str, str] = {
    # --- EN sense errors, check of 2026-10-08 ---------------------------
    # Every distinct German text of the feed since July went through the
    # real model; these phrases came out with a wrong or no sense. Count of
    # texts, then what the model made of it:
    #
    #   unterschiedlichen Intervallen   46  "different intervals" (WL's
    #                                       second phrase for irregular
    #                                       intervals, beside the one above)
    #   über Gleis 1 / 2                 9  "via 2 track", "via 1 track"
    #   kurzgeführt / kurz geführt      13  "line 5A operating short-
    #                                       running", "line 14A is short"
    #   Ausgang, Sperre, gesperrt        6  "Lock output", "Curfew", "must
    #                                       be locked"
    #   Weichentausch                    2  "Switch", "switchover"
    #   betriebslose Zeit                3  "busy time", "unoccupied time"
    #   Nebenfahrbahn                    1  "sidecar"
    #   aufrecht(er)halten               4  "held upright"
    #   Umleitung / verlegt nach         4  "according to" for "nach"
    #
    # The masked forms ("nicht angefahren", "unmittelbar nach", "Nr.",
    # "Bahnsteig") are what ``_normalise_for_translation`` writes for WL's
    # "nicht eingehalten", a cross street behind "nach", "ONr." and "Steig".
    "unterschiedlichen Intervallen": "irregular intervals",
    "unterschiedliche Intervalle": "irregular intervals",
    "über Gleis 1": "on track 1",
    "über Gleis 2": "on track 2",
    "Gleis 1": "track 1",
    "Gleis 2": "track 2",
    "kurzgeführt": "curtailed",
    "kurz geführt": "curtailed",
    "Ausgangssperre": "exit closure",
    "Sperre Ausgang": "exit closure",
    "Ausgang": "exit",
    "Sperre": "closure",
    "gesperrt": "closed",
    "Weichentausch": "switch replacement",
    "in der betriebslosen Zeit": "outside operating hours",
    "betriebslosen Zeit": "non-operating hours",
    "betriebslose Zeit": "non-operating hours",
    "Nebenfahrbahn": "service road",
    "aufrecht gehalten": "maintained",
    "aufrechtgehalten": "maintained",
    "aufrecht erhalten": "maintained",
    "aufrechterhalten": "maintained",
    # A glossed participle alone loses its auxiliary in the model ("line 5A
    # curtailed", "The stops … become not served", "can become maintained").
    # ``_normalise_for_translation`` puts "wird"/"werden" right in front of
    # the participle (:data:`_GLOSSED_PARTICIPLE_RE`), so the whole verb is
    # one term; after a modal the infinitive closes it.
    **{
        f"{aux} {participle}": f"{en_aux} {english}"
        for participle, english in (
            ("kurzgeführt", "curtailed"),
            ("kurz geführt", "curtailed"),
            ("gesperrt", "closed"),
            ("nicht angefahren", "not served"),
            ("aufrecht gehalten", "maintained"),
            ("aufrechtgehalten", "maintained"),
            ("aufrecht erhalten", "maintained"),
            ("aufrechterhalten", "maintained"),
            # "Die Linienführung der Linie 68A wird im Bereich der
            # Filmteichstraße angepasst" (KI-Wächter 21.11.-01.12.2026).
            ("angepasst", "adjusted"),
        )
        for aux, en_aux in (("wird", "is"), ("werden", "are"))
    },
    **{
        f"{modal} {participle} werden": f"{en_modal} be {english}"
        for participle, english in (
            ("kurzgeführt", "curtailed"),
            ("kurz geführt", "curtailed"),
            ("gesperrt", "closed"),
            ("nicht angefahren", "not served"),
            ("aufrecht gehalten", "maintained"),
            ("aufrechtgehalten", "maintained"),
            ("aufrecht erhalten", "maintained"),
            ("aufrechterhalten", "maintained"),
        )
        for modal, en_modal in (
            ("kann", "can"), ("können", "can"), ("muss", "must"), ("müssen", "must"),
        )
    },
    "bleiben aufrecht": "remain open",
    "bleibt aufrecht": "remains open",
    "Umleitung nach": "diversion to",
    "Haltestelle verlegt nach": "stop moved to",
    "verlegt nach": "moved to",
    "unmittelbar nach": "just after",
    "nicht angefahren": "not served",
    "Bahnsteig": "platform",
    "Nr.": "No.",
    "auf nahegelegene Haltestellen ausweichen": "switch to nearby stops",
    # "im Bereich der Wollzeile" came out "in the area of of Wollzeile": the
    # phrase above takes "im Bereich" and the model renders the article again.
    "im Bereich der": "in the area of the",
    "im Bereich des": "in the area of the",
    "Eingeschränkter Betrieb": "restricted service",
    # --- Compound idioms specific to ÖBB/WL ticker text ------------
    "Betrieb ab": "service from",
    # WL's ticker verbs. The model rendered "Kein Betrieb" as "No holding"
    # (2026-09-26), "Züge halten in Schleife" as "Trains keep in loop"
    # (still in the feed on 2026-10-03) and "Fahrtbehinderung wegen …" with
    # "because of", "for" or "due to" from one build to the next.
    "Kein Betrieb": "no service",
    "Betrieb nur zwischen": "service only between",
    # The heads of the short form of a disruption on several lines
    # (``_lines_in_short``): "Umleitungen: 36B A – B; 30A …", "37: Betrieb
    # nur A – B; …". "Umleitungen" only with the colon of that head: as a
    # noun inside a sentence the model has to build the verb around it, and
    # a fixed "diversions" left it none ("kommt es zu Umleitungen" →
    # "diversions occurs", on the EN feed until 2026-10-24).
    "Umleitungen:": "diversions:",
    # WL's sentence for diversions without a head ("Wegen Bauarbeiten im
    # Kreuzungsbereich … kommt es zu Umleitungen", all eight such texts in
    # the cache history), verb and noun together so the model has nothing
    # to build around. Left to the model it read "there are redirections"
    # (2026-10-24), while every other WL text says "diversion"; operator
    # wish 2026-10-24: "Der Feed soll ja mehrere Quellen vereinheitlichen."
    "kommt es zu Umleitungen": "there are diversions",
    "Betrieb nur": "service only",
    "Fahrtbehinderung wegen": "service obstruction due to",
    "Züge halten in Schleife": "trains stop in the loop",
    "Züge halten": "trains stop",
    "Züge halte": "trains stop",
    "Busse halten": "buses stop",
    "Ersatzbusse halten": "replacement buses stop",
    "Ersatzbus hält": "replacement bus stops",
    # The place forms ``_normalise_stop_verbs`` writes ("Busse halten an
    # Salvatorianerplatz", "Züge halten bei den Haltestellen der Linien 6
    # und 18"); the model left the preposition out or picked "for".
    "Züge halten an": "trains stop at",
    # "Züge halten nicht in der Station Hietzing" came out of the plain
    # "Züge halten" entry as "trains stop nicht …", which the model may
    # read either way.
    "Züge halten nicht": "trains do not stop",
    # What ``_STOP_NOT_SERVED_RULES`` writes for "kann die Haltestelle …
    # nicht einhalten" ("Die Linie 66A hält nicht an der Haltestelle
    # Atzgersdorf, Kirchenplatz in Richtung Reumannplatz"): the stop's name
    # follows, so the noun goes with the verb. The verb takes the number of
    # "kann"/"können", the noun its own ("Die Linie U6 kann die Stationen …").
    "hält nicht an der Haltestelle": "does not stop at",
    "hält nicht an den Haltestellen": "does not stop at",
    "hält nicht in der Station": "does not stop at",
    "hält nicht in den Stationen": "does not stop at",
    "halten nicht an der Haltestelle": "do not stop at",
    "halten nicht an den Haltestellen": "do not stop at",
    "halten nicht in der Station": "do not stop at",
    "halten nicht in den Stationen": "do not stop at",
    "Busse halten nicht": "buses do not stop",
    "Busse halten an": "buses stop at",
    "Ersatzbusse halten an": "replacement buses stop at",
    "Ersatzbus hält an": "replacement bus stops at",
    # With the line between noun and verb ("Ersatzbus 26E hält an …", see
    # ``_STOP_VERB``) the verb stands alone. A place follows it; "hält an"
    # at the end of a clause ("Die Störung hält an.") is rewritten before
    # the glossary sees it (``_PERSISTS_RE``).
    "hält an": "stops at",
    "hält gegenüber": "stops opposite",
    "hält bei Haltestelle der Linie": "stops at the stop of line",
    "hält bei den Haltestellen der Linien": "stops at the stops of lines",
    "Haltestelle aufgelassen": "stop closed",
    "bei Haltestelle der Linie": "at the stop of line",
    "bei den Haltestellen der Linien": "at the stops of lines",
    "Bussteig": "bus platform",
    # WL's stock referral. ``_normalise_for_translation`` drops the "aus"
    # that closes it, so the line list is the end of the sentence; the model
    # used to lose a line of a long list and fail the whole item back to
    # German (tram D, 49 builds on 2026-10-01).
    "Weichen Sie ersatzweise auf die Linien": "alternatively use lines",
    "Weichen Sie ersatzweise auf die Linie": "alternatively use line",
    # --- Street-addressing abbreviations ----------------------------
    # "ggü." (gegenüber) is the Baustellen-feed shorthand for
    # "opposite house number N" (e.g. "Simonygasse ggü. 2B"). Marian
    # leaves the unknown abbreviation verbatim, so the EN feed showed
    # the German "ggü." untranslated. Map it to the English "opp."
    # (opposite). Longest-first ordering makes the dotted form win
    # over the bare "ggü" so the period is preserved as "opp.".
    "ggü.": "opp.",
    "ggü": "opp",
}

#!/usr/bin/env python3
"""Load the translation model and translate three feed sentences (lock-check.yml).

The workflows install fixed versions from the lock files (code audit
2026-12-22, finding D; operator decision 2026-12-23). A pull request that
changes them, Dependabot's monthly one first of all, runs this script in a
venv installed exactly like ``update-cycle.yml``'s. It fails when the model
does not load with those versions, or when it translates one of the three
sentences differently from the model the feed runs today.

Why both: on 2026-12-17 torch 2.16.0 could no longer read the model's weights
of 2020, and on 2026-11-01 transformers 5 removed the pipeline task the feed
used. Both times the EN feed fell back to German while every check stayed
green, because the tests replace the model by a stand-in. A changed
translation is no failure in itself, but it would reach every new EN text
without anyone having looked at it; a cached translation stays as it is.

The expected texts are the model's raw output (before the feed's glossary and
cleanup) with torch 2.16.0+cpu, transformers 5.27.1, tokenizers 0.23.3 and
revision ``6f6b23ef`` of Helsinki-NLP/opus-mt-de-en, measured on 2026-12-23.
When a deliberate change alters them, look at the new texts and write them
here in the same pull request.

Exit status: 0 when the model loads and all three match, 1 otherwise.
"""

from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

# Run as ``python scripts/check_translation_model.py`` from the repository
# root: put the root on the path so ``src`` imports like in every script.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.feed_build import translator  # noqa: E402

# Real feed texts of 2026-12-23 (Christmas notice of 14 bus lines, 88B, 14A).
EXPECTED: tuple[tuple[str, str], ...] = (
    (
        "An Heiligabend und Silvester gelten für folgende Linien wegen geringer Nachfrage geänderte Betriebszeiten.",
        "On Christmas Eve and New Year's Eve, the following lines are subject to changed operating hours due to low demand.",
    ),
    # The feed masks "Fahrtbehinderung" and writes "service obstruction"
    # (glossary); the model alone says what stands here.
    (
        "Nach einer Fahrtbehinderung kommt es zu unterschiedlichen Intervallen.",
        "After a driving disability, there are different intervals.",
    ),
    (
        "Die Linie 14A wird in beiden Richtungen zwischen Laxenburger Straße und Matzleinsdorfer Platz umgeleitet.",
        "Line 14A is diverted in both directions between Laxenburger Straße and Matzleinsdorfer Platz.",
    ),
)


def _versions() -> str:
    parts = []
    for name in ("torch", "transformers", "tokenizers"):
        try:
            parts.append(f"{name} {metadata.version(name)}")
        except metadata.PackageNotFoundError:
            parts.append(f"{name} fehlt")
    return ", ".join(parts)


def main() -> int:
    print(f"Versionen: {_versions()}")
    pipe = translator._get_translation_pipeline()
    if pipe is None:
        print(
            f"FEHLER: Übersetzungsmodell nicht geladen: {translator._TRANSLATION_STATE.get('error')}",
            file=sys.stderr,
        )
        return 1
    print(f"Modell {translator._TRANSLATION_MODEL_NAME}, Revision {translator._model_revision(pipe)}")
    mismatches = 0
    for german, expected in EXPECTED:
        # The call of the feed's model pass (src/feed_build/model_pass.py).
        result = pipe(german, max_length=512, truncation=True)
        english = result[0]["translation_text"] if result else ""
        if english == expected:
            print(f"OK      {german}\n        -> {english}")
            continue
        mismatches += 1
        print(f"ANDERS  {german}\n        -> {english}\n        erwartet: {expected}")
    if mismatches:
        print(f"FEHLER: {mismatches} von {len(EXPECTED)} Sätzen anders übersetzt als erwartet.", file=sys.stderr)
        return 1
    print(f"Alle {len(EXPECTED)} Sätze wie erwartet übersetzt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env bash
# Regenerate .mypy-baseline.txt from the current source tree.
#
# Run this after intentionally changing the set of mypy errors —
# typically when fixing pre-existing errors or adding new code that
# legitimately surfaces new errors that should be allowlisted.
#
# Requirements:
# - Python 3.11
# - mypy 2.4.x and the types-* stubs from requirements-dev.txt, the file
#   mypy-strict.yml installs (stubs since 2026-11-01: without them mypy
#   sees fewer errors than CI, and the baseline would not match the gate)
#
# Usage:
#   bash scripts/regen_mypy_baseline.sh
# The script overwrites .mypy-baseline.txt at the repo root.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Install what CI installs: mypy and the stubs from requirements-dev.txt,
# with the same interpreter that runs mypy below.
python3 -m pip install -q --require-hashes -r requirements-dev.txt

CURRENT="$(mktemp)"
trap 'rm -f "$CURRENT"' EXIT

# `--no-pretty` flattens each error to a single line for parseable diffs.
# `python3 -m mypy` (not bare `mypy`) ensures we run the pip-installed
# version, not a PATH-earlier copy from uv/pipx that may be a different
# version. CI is unaffected (fresh runner has no shadow), but local dev
# environments often do.
python3 -m mypy --no-pretty src tests scripts > "$CURRENT" 2>&1 || true

# `grep` exits 1 when there are no matches; under `set -e`/`pipefail`
# that would abort before we write the (legitimately empty) baseline.
{
  grep -E " error:" "$CURRENT" || true
} | sed -E 's/^([^:]+):[0-9]+(:[0-9]+)?: /\1: /' \
  | sort > .mypy-baseline.txt

echo "Wrote .mypy-baseline.txt ($(wc -l < .mypy-baseline.txt) lines)"

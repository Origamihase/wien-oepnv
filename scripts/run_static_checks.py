#!/usr/bin/env python3
"""Run project static analysis helpers (ruff + mypy + bandit + pip-audit).

This utility mirrors the checks executed in the CI workflow so that
contributors can reproduce the results locally with a single command.
"""

from __future__ import annotations

import argparse
# Bandit B404: subprocess is required to invoke ruff/mypy/bandit/pip-audit
# from this internal helper. Inputs are static lists, never user-supplied.
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.files import read_capped_text  # noqa: E402

# Advisories the audit passes over: no fixed version exists, and the feed does
# not run the code concerned. An entry goes once a fixed version is out.
# CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9, published 2026-12-22): a crafted image
# crashes ``ImageMath`` in Pillow up to 13.0.0. Pillow is a development tool
# here (``requirements-dev.txt``, the project's own images), no workflow that
# writes the feed installs it, and no script uses ``ImageMath``.
_AUDIT_EXCEPTIONS = ("CVE-2026-137940",)

# The lock files pip-audit reads as they are: fixed versions with hashes, so
# ``--disable-pip`` audits exactly the pins, without resolving anything
# (scripts/lock_requirements.sh, since 2026-12-23).
_AUDIT_LOCK_FILES = ("requirements.txt", "requirements-dev.txt", "requirements-bandit.txt")
# torch is locked apart, as the CPU wheel of the PyTorch index
# (``torch==2.16.0+cpu``). PyPI knows no ``+cpu`` version, so pip-audit would
# skip it ("Dependency not found on PyPI"); its advisories are those of the
# public version, which ``_torch_public_requirement`` hands to a second run.
_TORCH_LOCK_FILE = "requirements-torch.txt"
#: The torch lock has about a kilobyte: one requirement with one hash.
_TORCH_LOCK_MAX_BYTES = 64 * 1024


def _torch_public_requirement(lock_file: Path) -> str | None:
    """``torch==<version>`` without the local label, from *lock_file*.

    ``None`` when the file is missing or pins no torch: the audit then fails,
    because the feed workflows install torch from this file.
    """
    text = read_capped_text(lock_file, _TORCH_LOCK_MAX_BYTES, label="torch lock")
    if text is None:
        return None
    for line in text.splitlines():
        if line.startswith("torch=="):
            version = line.removeprefix("torch==").split()[0].split("+", 1)[0]
            return f"torch=={version}" if version else None
    return None


def _run(command: list[str]) -> int:
    """Execute *command* inside the project root and stream the output."""
    print("→", " ".join(command), flush=True)
    try:
        # Enforce a 5-minute timeout for static checks.
        # Bandit B603: command is a static list, never user-supplied.
        completed = subprocess.run(  # nosec B603
            command, cwd=PROJECT_ROOT, check=False, shell=False, timeout=300
        )
        return completed.returncode
    except subprocess.TimeoutExpired:
        print(f"Command timed out after 300s: {' '.join(command)}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Allow ruff to apply autofixes before running mypy.",
    )
    parser.add_argument(
        "--ruff-args",
        nargs=argparse.REMAINDER,
        help="Additional arguments forwarded to 'ruff check'.",
    )
    args = parser.parse_args()

    ruff_command = ["ruff", "check"]
    if args.fix:
        ruff_command.append("--fix")
    if args.ruff_args:
        ruff_command.extend(args.ruff_args)

    exit_codes = []

    exit_codes.append(_run(ruff_command))

    # Mypy is configured via pyproject.toml
    exit_codes.append(_run(["mypy"]))

    # Run bandit security check
    # -r: recursive
    # -q: quiet (only errors)
    # -c: config file (optional, we use defaults for now)
    # We target src/ and scripts/
    bandit_cmd = ["bandit", "-r", "src", "scripts", "-q"]
    exit_codes.append(_run(bandit_cmd))

    scanner = PROJECT_ROOT / "scripts" / "scan_secrets.py"
    # Enforce secret scanning failure
    exit_codes.append(_run([sys.executable, str(scanner)]))

    # C901 complexity gate vs .c901-baseline.txt allowlist (src/ and
    # scripts/). Fails on any difference from the baseline, including a
    # function that got simpler (lock it in with
    # scripts/regen_c901_baseline.sh), and when ruff cannot measure.
    complexity_gate = PROJECT_ROOT / "scripts" / "check_complexity.py"
    exit_codes.append(_run([sys.executable, str(complexity_gate)]))

    # Dashboard i18n coverage gate. Every ``data-i18n*`` attribute in
    # docs/site.html must have a matching key in the ``I18N_EN`` dict
    # in docs/assets/site-js/. Catches the regression that left section
    # headings + footer untranslated when the bilingual UI shipped.
    i18n_gate = PROJECT_ROOT / "scripts" / "check_i18n_coverage.py"
    exit_codes.append(_run([sys.executable, str(i18n_gate)]))

    # Run pip-audit to check for known vulnerabilities in dependencies.
    # We restrict the audit to our explicit dependencies to avoid failing on
    # global toolchain packages (like ``pip`` itself) over which we have no
    # direct control in the CI runner.
    #
    # Every advisory fails the check except those in ``_AUDIT_EXCEPTIONS``.
    # Up to 2026-11-01 the list carried 14 advisory IDs of the
    # ``transformers`` 4.x line (planted-model RCE family, CVE-2026-1839,
    # CVE-2026-80047, …). Since the move to ``transformers`` 5 (direct Marian
    # call, ``src.feed_build.translator._MarianTranslator``) OSV lists none
    # for the installed version.
    #
    # Since 2026-12-23 the files are lock files: every version is fixed, so
    # an advisory turns the check red until the lock moves past it, also for
    # a package that is only a dependency of a dependency.
    ignore_args = [part for advisory in _AUDIT_EXCEPTIONS for part in ("--ignore-vuln", advisory)]
    lock_args = [part for lock_file in _AUDIT_LOCK_FILES for part in ("-r", lock_file)]
    exit_codes.append(_run(["pip-audit", "--disable-pip", *lock_args, *ignore_args]))

    torch_requirement = _torch_public_requirement(PROJECT_ROOT / _TORCH_LOCK_FILE)
    if torch_requirement is None:
        print(f"pip-audit: {_TORCH_LOCK_FILE} fehlt oder nennt kein torch.", file=sys.stderr)
        exit_codes.append(1)
    else:
        with tempfile.TemporaryDirectory() as scratch:
            torch_file = Path(scratch) / "torch-public.txt"
            torch_file.write_text(torch_requirement + "\n", encoding="utf-8")
            exit_codes.append(
                _run(["pip-audit", "--disable-pip", "--no-deps", "-r", str(torch_file), *ignore_args])
            )

    # Fail if any check failed. ``max()`` is wrong here: a subprocess
    # killed by a signal (SIGKILL/SIGSEGV/OOM-killer) returns a *negative*
    # code on POSIX, so ``max([0, -9, 0])`` would be ``0`` and the run
    # would be reported green even though e.g. mypy was OOM-killed mid-check.
    return 1 if any(code != 0 for code in exit_codes) else 0


if __name__ == "__main__":
    sys.exit(main())

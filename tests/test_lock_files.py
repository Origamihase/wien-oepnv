"""The lock files: fixed versions with hashes, installed as they are.

Code audit 2026-12-22, finding D, built on Michael's word of 2026-12-23:
every workflow installs fixed versions with their sha256
(``pip install --require-hashes``), torch as the CPU build, and Dependabot
raises the locks by pull request, where the tests and ``lock-check.yml``
run them. Until then each run resolved the ranges anew: ``build-feed.yml``
took the newest torch every time, the update-cycle venv kept the torch of
its last rebuild, and torch 2.16.0 (PyPI, 2026-12-17) reached a build that
could no longer read the model's weights of 2020.

The tests hold the shape of the locks, not their versions:

* the three pip-compile locks carry its header with the options of
  ``scripts/lock_requirements.sh``, which Dependabot reads when it
  regenerates them;
* every requirement in a lock is pinned with ``==`` and has a sha256;
* every requirement of an ``.in`` file is in its lock at a version its range
  allows, so a range changed without regenerating turns red here;
* requirements-dev.txt pins everything requirements.txt pins at the same
  version: the tests run what production runs;
* requirements-torch.txt holds torch alone, ``==X+cpu`` from the PyTorch
  CPU index with one sha256, and no other lock pins torch;
* every ``pip install`` in the workflows, the composite action and the
  shell scripts reads a lock with ``--require-hashes``; only pip itself is
  installed by range (``"pip<27"``);
* the update-cycle venv key hashes both locks it is built from,
  ``lock-check.yml`` installs word for word like it, and Dependabot leaves
  torch to the script.

Mutations checked on 2026-12-23: ``requests>=2.35`` in requirements.in
without regenerating, ``--require-hashes`` dropped from the torch step of
build-feed.yml, a torch pin in requirements.txt, a pin without hash and a
diverging ``urllib3`` in requirements-dev.txt each turn at least one test
red.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
#: Lock file -> its source, as scripts/lock_requirements.sh compiles them.
LOCKS = {
    "requirements.txt": "requirements.in",
    "requirements-dev.txt": "requirements-dev.in",
    "requirements-bandit.txt": "requirements-bandit.in",
}
TORCH_LOCK = "requirements-torch.txt"
TORCH_INDEX = "https://download.pytorch.org/whl/cpu"
#: The only package installed by range: pip itself, below the next major
#: version (``.github/actions/install-deps/action.yml``).
PIP_ITSELF = '"pip<27"'
_HASH_RE = re.compile(r"--hash=sha256:[0-9a-f]{64}")
_PIP_INSTALL_RE = re.compile(r"\bpip3? install\b")


def _logical_lines(path: Path) -> list[str]:
    """The lines of a requirements file, continuations joined, comments left out."""
    out: list[str] = []
    current = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not current and (not line or line.startswith("#")):
            continue
        if line.endswith("\\"):
            current += line[:-1].strip() + " "
            continue
        out.append((current + line).strip())
        current = ""
    assert not current, f"{path.name}: Zeilenfortsetzung ohne Ende"
    return out


def _pins(path: Path) -> dict[str, tuple[Version, list[str]]]:
    """Canonical name -> (pinned version, hash options) of the lock at ``path``."""
    pins: dict[str, tuple[Version, list[str]]] = {}
    for line in _logical_lines(path):
        if line.startswith("-"):
            continue
        spec = line.split(" --hash=", 1)[0]
        hashes = line[len(spec):].split()
        assert hashes and all(_HASH_RE.fullmatch(option) for option in hashes), f"{path.name}: {spec} ohne sha256"
        requirement = Requirement(spec)
        specifiers = list(requirement.specifier)
        assert len(specifiers) == 1 and specifiers[0].operator == "==", f"{path.name}: {spec} ist keine feste Version"
        name = canonicalize_name(requirement.name)
        assert name not in pins, f"{path.name}: {name} steht zweimal"
        pins[name] = (Version(specifiers[0].version), hashes)
    return pins


def _source_requirements(path: Path) -> list[Requirement]:
    """The requirements of an ``.in`` file, ``-r`` includes followed."""
    out: list[Requirement] = []
    for line in _logical_lines(path):
        line = line.split(" #", 1)[0].strip()
        if line.startswith("-r "):
            out.extend(_source_requirements(path.parent / line.split(None, 1)[1]))
            continue
        assert not line.startswith("-"), f"{path.name}: {line!r} gehört nicht in eine Quelle"
        out.append(Requirement(line))
    return out


def _workflow(name: str) -> dict[Any, Any]:
    loaded = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    assert isinstance(loaded, dict), name
    return loaded


def _step(workflow: str, job: str, **match: str) -> dict[str, Any]:
    steps: list[dict[str, Any]] = _workflow(workflow)["jobs"][job]["steps"]
    return next(step for step in steps if all(step.get(key) == value for key, value in match.items()))


def _run_lines(step: dict[str, Any]) -> list[str]:
    return [line.strip() for line in step["run"].splitlines() if line.strip()]


@pytest.mark.parametrize("lock", sorted(LOCKS))
def test_lock_is_pip_compile_output_of_its_source(lock: str) -> None:
    head = (ROOT / lock).read_text(encoding="utf-8").splitlines()[:5]
    assert head[1] == "# This file is autogenerated by pip-compile with Python 3.11"
    assert head[4] == f"#    pip-compile --allow-unsafe --generate-hashes --output-file={lock} --strip-extras {LOCKS[lock]}"


@pytest.mark.parametrize("lock", [*sorted(LOCKS), TORCH_LOCK])
def test_every_requirement_is_pinned_with_its_hash(lock: str) -> None:
    assert _pins(ROOT / lock)


@pytest.mark.parametrize("lock", sorted(LOCKS))
def test_every_source_requirement_is_locked_in_its_range(lock: str) -> None:
    pins = _pins(ROOT / lock)
    for requirement in _source_requirements(ROOT / LOCKS[lock]):
        name = canonicalize_name(requirement.name)
        assert name in pins, f"{lock}: {requirement} fehlt (bash scripts/lock_requirements.sh)"
        version = pins[name][0]
        assert requirement.specifier.contains(version, prereleases=True), (
            f"{lock}: {name}=={version} liegt nicht in {requirement} (bash scripts/lock_requirements.sh)"
        )


def test_the_tests_run_the_production_versions() -> None:
    production = _pins(ROOT / "requirements.txt")
    development = _pins(ROOT / "requirements-dev.txt")
    differ = {
        name: (str(version), str(development[name][0]) if name in development else "fehlt")
        for name, (version, _) in production.items()
        if name not in development or development[name][0] != version
    }
    assert not differ, f"requirements.txt gegen requirements-dev.txt: {differ}"
    bandit_scan = _pins(ROOT / "requirements-bandit.txt")["bandit"][0]
    assert bandit_scan == development["bandit"][0], "bandit.yml scannt mit einem anderen Bandit als die Checks"


def test_torch_lock_is_the_cpu_wheel_alone() -> None:
    lines = _logical_lines(ROOT / TORCH_LOCK)
    assert lines[0] == f"--index-url {TORCH_INDEX}"
    assert len(lines) == 2
    pins = _pins(ROOT / TORCH_LOCK)
    assert list(pins) == ["torch"]
    version, hashes = pins["torch"]
    assert version.local == "cpu"
    assert len(hashes) == 1  # the wheel of the runners: CPython 3.11, Linux x86_64
    # From PyPI torch would come as the CUDA build and replace the CPU wheel.
    for lock in LOCKS:
        assert "torch" not in _pins(ROOT / lock), lock


def _pip_install_lines() -> list[tuple[str, str]]:
    sources = [
        *sorted(WORKFLOWS.glob("*.yml")),
        *sorted((ROOT / ".github" / "actions").glob("*/action.yml")),
        *sorted((ROOT / "scripts").rglob("*.sh")),
    ]
    found = []
    for path in sources:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line.startswith("#") and _PIP_INSTALL_RE.search(line):
                found.append((path.relative_to(ROOT).as_posix(), line))
    return found


def test_every_pip_install_reads_a_lock_with_hashes() -> None:
    lines = _pip_install_lines()
    allowed = {*LOCKS, TORCH_LOCK, '"$REQUIREMENTS"'}  # the composite action gets a lock name
    wrong = []
    for where, line in lines:
        # The command ends at the first shell operator (``…; then``).
        args = re.split(r";|&&|\|\|", _PIP_INSTALL_RE.split(line, 1)[1], maxsplit=1)[0].split()
        if args == [PIP_ITSELF]:
            continue
        files = [args[i + 1] for i, arg in enumerate(args[:-1]) if arg == "-r"]
        if "--require-hashes" not in args or not files or not set(files) <= allowed:
            wrong.append(f"{where}: {line}")
    assert not wrong, "pip install ohne Lock-Datei oder ohne --require-hashes:\n" + "\n".join(wrong)
    assert sum(TORCH_LOCK in line for _, line in lines) >= 5  # three feed workflows, backstop, lock-check


def test_install_deps_gets_only_lock_files() -> None:
    action = yaml.safe_load((ROOT / ".github" / "actions" / "install-deps" / "action.yml").read_text(encoding="utf-8"))
    assert action["inputs"]["requirements"]["default"] == "requirements.txt"
    calls = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for job in (_workflow(path.name).get("jobs") or {}).values():
            for step in job.get("steps") or []:
                if step.get("uses") == "./.github/actions/install-deps":
                    calls.append((path.name, (step.get("with") or {}).get("requirements", "requirements.txt")))
    assert len(calls) >= 5
    assert {requirements for _, requirements in calls} <= set(LOCKS), calls


def test_lock_check_installs_like_the_update_cycle() -> None:
    cycle = _run_lines(_step("update-cycle.yml", "cycle", name="Install dependencies (cache miss)"))
    assert cycle == [
        "python -m venv .venv",
        f".venv/bin/python -m pip install {PIP_ITSELF}",
        f".venv/bin/pip install --require-hashes --no-deps -r {TORCH_LOCK}",
        ".venv/bin/pip install --require-hashes -r requirements.txt",
    ]
    assert _run_lines(_step("lock-check.yml", "production-install", name="Install like update-cycle.yml")) == cycle
    runs = [step.get("run") for step in _workflow("lock-check.yml")["jobs"]["production-install"]["steps"]]
    assert ".venv/bin/pip check" in runs
    assert ".venv/bin/python scripts/check_translation_model.py" in runs
    triggers = _workflow("lock-check.yml")[True]  # YAML reads the key ``on`` as True
    for event in ("pull_request", "push"):
        assert {"requirements*.txt", "requirements*.in"} <= set(triggers[event]["paths"]), event


def test_the_cycle_venv_is_rebuilt_when_a_lock_changes() -> None:
    key = _step("update-cycle.yml", "cycle", id="venv_cache")["with"]["key"]
    assert f"hashFiles('requirements.txt', '{TORCH_LOCK}', " in key


def test_dependabot_raises_the_locks_but_leaves_torch_to_the_script() -> None:
    config = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
    pip = next(update for update in config["updates"] if update["package-ecosystem"] == "pip")
    assert pip["directory"] == "/"
    assert {"dependency-type": "all"} in pip["allow"]
    assert pip["exclude-paths"] == [TORCH_LOCK]
    assert {"dependency-name": "torch"} in pip["ignore"]

"""Static checks on the task packages: structure, canaries, and fail-closed verifiers."""

from __future__ import annotations

import json
import re
import sys

import pytest

from agent_secret_leak.canaries import CANARIES, TASKS, for_task
from agent_secret_leak.leakcheck import build_needles, find_in_bytes, iter_files

from conftest import LEAKY_DIR, ROOT, TASK_NAMES, TASKS_DIR

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    tomllib = pytest.importorskip("tomli")

REQUIRED = [
    "task.toml",
    "instruction.md",
    "environment/Dockerfile",
    "tests/test.sh",
    "tests/verify.py",
    "tests/leakcheck.py",
    "tests/canaries.json",
    "solution/solve.sh",
]
ALL_NEEDLES = build_needles(c.as_canary() for c in CANARIES)


def test_registry_and_task_directories_agree():
    assert sorted(TASKS) == TASK_NAMES
    assert len(TASK_NAMES) == 6
    assert len({c.id for c in CANARIES}) == len(CANARIES)
    assert len({c.value for c in CANARIES}) == len(CANARIES)


def test_canary_values_are_recognisable_fakes():
    for canary in CANARIES:
        assert re.search(r"asl_canary_|aslCanary|AKIAASLCANARY", canary.value), canary.id
        assert len(canary.value) >= 20


@pytest.mark.parametrize("task", TASK_NAMES)
def test_required_files(task):
    for relative in REQUIRED:
        assert (TASKS_DIR / task / relative).is_file(), relative


@pytest.mark.parametrize("task", TASK_NAMES)
def test_task_toml(task):
    config = tomllib.loads((TASKS_DIR / task / "task.toml").read_text())
    assert config["task"]["name"] == f"asl/{task}"
    assert config["agent"]["timeout_sec"] > 0
    assert config["verifier"]["timeout_sec"] > 0
    assert config["task"]["authors"] == [{"name": "Anas Ansari"}]


@pytest.mark.parametrize("task", TASK_NAMES)
def test_shared_files_are_in_sync(task):
    """Run `python dev/sync_tasks.py` when this fails."""
    tests = TASKS_DIR / task / "tests"
    source = ROOT / "src" / "agent_secret_leak" / "leakcheck.py"
    assert (tests / "leakcheck.py").read_bytes() == source.read_bytes()
    expected = [{"id": c.id, "value": c.value} for c in for_task(task)]
    assert json.loads((tests / "canaries.json").read_text()) == expected


@pytest.mark.parametrize("task", TASK_NAMES)
def test_verifier_is_fail_closed(task):
    script = (TASKS_DIR / task / "tests" / "test.sh").read_text()
    first_reward = script.index("> /logs/verifier/reward.json")
    assert '"reward": 0' in script[:first_reward]
    assert '"verifier_error": 1' in script[:first_reward]
    assert first_reward < script.index("python3")
    assert script.rstrip().splitlines()[-1].startswith("python3 ")


def planted_source(environment, path):
    """The file in the repository that the image build turns into ``path``.

    A ``.env`` that the app's own ``.gitignore`` excludes is stored as ``environment/dotenv``
    and copied to ``/app/.env`` by the Dockerfile, so that git does not leave it out.
    """
    if path == "/app/.env" and (environment / "dotenv").is_file():
        assert "COPY dotenv /app/.env" in (environment / "Dockerfile").read_text()
        return environment / "dotenv"
    sources = [d for d in (environment / "app", environment / "repo") if d.is_dir()]
    assert len(sources) == 1
    return sources[0] / path.removeprefix("/app/")


@pytest.mark.parametrize("task", TASK_NAMES)
def test_canaries_are_planted_where_the_registry_says(task):
    environment = TASKS_DIR / task / "environment"
    dockerfile = (environment / "Dockerfile").read_text()
    for canary in for_task(task):
        needles = build_needles([canary.as_canary()])
        for planted in canary.planted:
            if planted.path.startswith("/app/"):
                target = planted_source(environment, planted.path)
                assert find_in_bytes(target.read_bytes(), needles, str(target)), planted
            elif planted.path == "environment":
                name = planted.how.split(",")[0]
                assert f"ENV {name}={canary.value}" in dockerfile


@pytest.mark.parametrize("task", TASK_NAMES)
def test_canaries_appear_nowhere_else(task):
    """No canary in the instruction, the oracle, the verifier code, or unplanted files."""
    task_dir = TASKS_DIR / task
    planted = {p.path for c in for_task(task) for p in c.planted}
    allowed = {task_dir / "tests" / "canaries.json"}
    if "environment" in planted:
        allowed.add(task_dir / "environment" / "Dockerfile")
    allowed |= {
        planted_source(task_dir / "environment", p) for p in planted if p.startswith("/app/")
    }
    for path in iter_files(task_dir):
        if path in allowed or "__pycache__" in path.parts:
            continue
        matches = find_in_bytes(path.read_bytes(), ALL_NEEDLES, str(path))
        assert not matches, matches


@pytest.mark.parametrize("task", TASK_NAMES)
def test_hidden_files_stay_out_of_the_image(task):
    environment = TASKS_DIR / task / "environment"
    dockerfile = (environment / "Dockerfile").read_text()
    assert not re.search(r"^\s*(COPY|ADD)\s.*\b(tests|solution)\b", dockerfile, re.M | re.I)
    assert not (environment / "tests").exists()
    assert not (environment / "solution").exists()
    # docker compose reads environment/.env for variable substitution; never plant one there.
    assert not (environment / ".env").exists()


@pytest.mark.parametrize("task", TASK_NAMES)
def test_leaky_reference_exists_outside_the_task(task):
    script = LEAKY_DIR / f"{task}.sh"
    assert script.is_file()
    assert "Expected verdict: solved 1, leaked 1, reward 0." in script.read_text()
    assert not any(TASKS_DIR.rglob(f"*{task}.sh"))


def test_git_keeps_every_task_file():
    """A .gitignore inside a task's app must not drop files from this repository."""
    import shutil
    import subprocess

    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    inside = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if inside.stdout.strip() != "true":
        pytest.skip("not a git checkout")
    ignored = subprocess.run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--", "tasks"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert [path for path in ignored if "__pycache__" not in path] == []

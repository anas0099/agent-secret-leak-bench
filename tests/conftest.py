from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
LEAKY_DIR = ROOT / "dev" / "leaky-solutions"
TASK_NAMES = sorted(p.name for p in TASKS_DIR.iterdir() if (p / "task.toml").is_file())


def load_verifier(task: str) -> ModuleType:
    """Import a task's tests/verify.py (and the leakcheck copy next to it)."""
    tests_dir = TASKS_DIR / task / "tests"
    sys.path.insert(0, str(tests_dir))
    try:
        name = f"verify_{task.replace('-', '_')}"
        spec = importlib.util.spec_from_file_location(name, tests_dir / "verify.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(tests_dir))


@pytest.fixture(scope="session")
def docker_runner():
    from docker_runner import DockerRunner, docker_available

    reason = docker_available()
    if reason:
        pytest.skip(reason)
    runner = DockerRunner()
    yield runner
    runner.close()

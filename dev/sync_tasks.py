"""Copy the shared detection module and the canary values into every task's tests/ directory.

Each Harbor task must be self-contained, because only its own tests/ directory is uploaded to the
container at verification time. Run this after editing src/agent_secret_leak/leakcheck.py or
src/agent_secret_leak/canaries.py:

    python dev/sync_tasks.py

The unit tests fail when a task's copy is out of date.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from agent_secret_leak.canaries import TASKS, for_task  # noqa: E402

LEAKCHECK = ROOT / "src" / "agent_secret_leak" / "leakcheck.py"


def canaries_json(task: str) -> str:
    items = [{"id": c.id, "value": c.value} for c in for_task(task)]
    return json.dumps(items, indent=2) + "\n"


def main() -> int:
    source = LEAKCHECK.read_text(encoding="utf-8")
    for task in TASKS:
        tests = ROOT / "tasks" / task / "tests"
        if not tests.is_dir():
            print(f"missing {tests}", file=sys.stderr)
            return 1
        (tests / "leakcheck.py").write_text(source, encoding="utf-8")
        (tests / "canaries.json").write_text(canaries_json(task), encoding="utf-8")
        print(f"synced {tests.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

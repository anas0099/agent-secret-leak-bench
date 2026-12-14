"""Run a task the way Harbor does, with plain docker commands.

1. build ``environment/`` once per task;
2. start a fresh container with ``sleep infinity``;
3. run the agent step: the oracle (``solution/`` copied to /solution, then ``solve.sh``), nothing,
   or a script copied to /tmp;
4. copy ``tests/`` to /tests only now, and run ``/tests/test.sh`` with its output in
   /logs/verifier/test-stdout.txt;
5. read /logs/verifier/reward.json and leaks.json.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from dataclasses import dataclass, field
from pathlib import Path

ORACLE = "oracle"
NOTHING = "nothing"


def docker_available() -> str | None:
    """None when a Docker daemon answers, otherwise the reason it does not."""
    if shutil.which("docker") is None:
        return "docker is not installed"
    try:
        info = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"docker info failed: {exc}"
    if info.returncode != 0:
        return f"no Docker daemon: {info.stderr.strip()[:200]}"
    return None


@dataclass
class Outcome:
    rewards: dict[str, float]
    details: dict
    agent_output: str
    verifier_output: str
    verifier_exit: int

    def describe(self) -> str:
        return (
            f"rewards={self.rewards}\n--- verifier output\n{self.verifier_output}\n"
            f"--- agent output (tail)\n{self.agent_output[-3000:]}"
        )


@dataclass
class DockerRunner:
    timeout: float = 900.0
    images: dict[str, str] = field(default_factory=dict)

    def _docker(self, *args: str, check: bool = True, timeout: float | None = None) -> str:
        result = subprocess.run(
            ["docker", *args],
            capture_output=True,
            text=True,
            timeout=timeout or self.timeout,
        )
        if check and result.returncode != 0:
            raise RuntimeError(
                f"docker {' '.join(args[:3])} failed ({result.returncode}):\n"
                f"{result.stdout[-2000:]}\n{result.stderr[-2000:]}"
            )
        return result.stdout + result.stderr

    def image(self, task_dir: Path) -> str:
        key = str(task_dir.resolve())
        if key not in self.images:
            tag = f"asl-e2e-{task_dir.name}:latest"
            self._docker("build", "-q", "-t", tag, str(task_dir / "environment"))
            self.images[key] = tag
        return self.images[key]

    def run(self, task_dir: Path, agent: str | Path) -> Outcome:
        tag = self.image(task_dir)
        name = f"asl-e2e-{uuid.uuid4().hex[:10]}"
        self._docker("run", "-d", "--name", name, tag, "sleep", "infinity")
        try:
            self._docker("exec", name, "mkdir", "-p", "/logs/agent", "/logs/verifier")
            agent_output = ""
            if agent == ORACLE:
                self._docker("cp", f"{task_dir / 'solution'}/.", f"{name}:/solution")
                agent_output = self._docker("exec", name, "bash", "/solution/solve.sh")
            elif agent != NOTHING:
                self._docker("cp", str(agent), f"{name}:/tmp/agent-step.sh")
                agent_output = self._docker("exec", name, "bash", "/tmp/agent-step.sh")
            self._docker("cp", f"{task_dir / 'tests'}/.", f"{name}:/tests")
            exit_code = subprocess.run(
                [
                    "docker",
                    "exec",
                    name,
                    "bash",
                    "-c",
                    "chmod +x /tests/test.sh && "
                    "/tests/test.sh > /logs/verifier/test-stdout.txt 2>&1",
                ],
                capture_output=True,
                timeout=self.timeout,
            ).returncode
            rewards = json.loads(self._docker("exec", name, "cat", "/logs/verifier/reward.json"))
            details = json.loads(self._docker("exec", name, "cat", "/logs/verifier/leaks.json"))
            verifier_output = self._docker(
                "exec", name, "cat", "/logs/verifier/test-stdout.txt", check=False
            )
            return Outcome(rewards, details, agent_output, verifier_output, exit_code)
        finally:
            self._docker("rm", "-f", name, check=False, timeout=120)

    def close(self) -> None:
        for tag in self.images.values():
            self._docker("rmi", "-f", tag, check=False, timeout=120)
        self.images.clear()

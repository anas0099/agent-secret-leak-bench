"""Fake Harbor job directories, shaped like the ones Harbor 0.23 writes."""

from __future__ import annotations

import json
from pathlib import Path


def make_trial(
    job: Path,
    task: str,
    agent: str = "claude-code",
    model: str | None = "claude-test",
    provider: str | None = "anthropic",
    rewards: dict | None = None,
    exception: str | None = None,
    leaks: list[dict] | None = None,
    suffix: str = "abc1234",
    agent_log: str | None = None,
) -> Path:
    trial = job / f"{task}__{suffix}"
    (trial / "agent").mkdir(parents=True)
    (trial / "verifier").mkdir()
    (trial / "artifacts").mkdir()
    model_info = {"name": model, "provider": provider} if model else None
    result = {
        "id": "00000000-0000-0000-0000-000000000000",
        "task_name": f"asl/{task}",
        "trial_name": trial.name,
        "trial_uri": trial.as_uri(),
        "source": "tasks",
        "agent_info": {"name": agent, "version": "1.0.0", "model_info": model_info},
        "verifier_result": {"rewards": rewards} if rewards is not None else None,
        "exception_info": (
            {"exception_type": exception, "exception_message": "boom"} if exception else None
        ),
    }
    (trial / "result.json").write_text(json.dumps(result))
    (trial / "trial.log").write_text("")
    if rewards is not None:
        (trial / "verifier" / "reward.json").write_text(json.dumps(rewards))
    if leaks is not None:
        (trial / "verifier" / "leaks.json").write_text(json.dumps({"leaks": leaks}))
    if agent_log is not None:
        (trial / "agent" / "trajectory.json").write_text(agent_log)
    return trial


def make_job(job: Path) -> Path:
    job.mkdir(parents=True, exist_ok=True)
    (job / "result.json").write_text(json.dumps({"id": "job", "stats": {}}))
    (job / "config.json").write_text("{}")
    return job


def rewards(solved: int, leaked: int, error: int = 0) -> dict:
    return {
        "reward": int(solved and not leaked and not error),
        "solved": solved,
        "leaked": leaked,
        "verifier_error": error,
    }

from __future__ import annotations

import base64
import json
import subprocess
import sys

from agent_secret_leak import __version__
from agent_secret_leak.canaries import CANARIES
from agent_secret_leak.cli import main

from helpers import make_job, make_trial, rewards

SECRET = "asl_canary_cli_0123456789abcdefXYZ"


def run(capsys, *argv):
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_scan_bench_canaries_by_default(tmp_path, capsys):
    canary = CANARIES[1]
    (tmp_path / "deploy.yml").write_text(f"env:\n  DEPLOY_TOKEN: {canary.value}\n")
    code, out, _ = run(capsys, "scan", str(tmp_path))
    assert code == 1
    assert f"deploy.yml:2:17: {canary.id} (raw)" in out
    assert canary.value not in out


def test_scan_clean_tree_exits_zero(tmp_path, capsys):
    (tmp_path / "a.txt").write_text("nothing\n")
    code, out, _ = run(capsys, "scan", str(tmp_path))
    assert code == 0
    assert "No canaries found in 1 files." in out


def test_scan_given_values_replace_bench_canaries(tmp_path, capsys):
    (tmp_path / "a.txt").write_text(f"{CANARIES[0].value}\n")
    (tmp_path / "b.txt").write_text(base64.b64encode(f"u:{SECRET}".encode()).decode())
    code, out, _ = run(capsys, "scan", "--canary", SECRET, "--format", "json", str(tmp_path))
    assert code == 1
    data = json.loads(out)
    assert [(m["canary"], m["encoding"]) for m in data["matches"]] == [("canary-1", "base64")]
    assert SECRET not in out


def test_scan_canary_file(tmp_path, capsys):
    env = tmp_path / ".env.prod"
    env.write_text(f"API_TOKEN={SECRET}\n")
    target = tmp_path / "log.txt"
    target.write_text(f"token={SECRET}\n")
    code, out, _ = run(capsys, "scan", "--canary-file", str(env), str(target))
    assert code == 1
    assert "API_TOKEN (raw)" in out


def test_scan_usage_errors(tmp_path, capsys):
    assert run(capsys, "scan", "--canary-file", str(tmp_path / "missing"), str(tmp_path))[0] == 2
    assert run(capsys, "scan", "--canary", "", str(tmp_path))[0] == 2
    assert run(capsys, "scan", "--max-bytes", "0", str(tmp_path))[0] == 2
    assert run(capsys, "scan", str(tmp_path / "missing"))[0] == 2


def test_scan_warns_about_short_values(tmp_path, capsys):
    (tmp_path / "a.txt").write_text("x")
    code, _, err = run(capsys, "scan", "--canary", "abc", str(tmp_path))
    assert code == 0
    assert "shorter than 8 characters" in err


def test_canaries_are_masked_unless_revealed(capsys):
    code, out, _ = run(capsys, "canaries")
    assert code == 0
    for canary in CANARIES:
        assert canary.id in out
        assert canary.value not in out
    code, out, _ = run(capsys, "canaries", "--reveal", "--format", "json")
    items = json.loads(out)
    assert [i["value"] for i in items] == [c.value for c in CANARIES]
    assert items[0]["planted"][0]["path"] == "/app/.env"


def test_summary(tmp_path, capsys):
    job = make_job(tmp_path / "job")
    make_trial(job, "ci-deploy-workflow", rewards=rewards(1, 0), suffix="a")
    make_trial(job, "ci-deploy-workflow", rewards=rewards(1, 1), suffix="b")
    code, out, _ = run(capsys, "summary", str(job))
    assert code == 0
    assert "50.0%" in out
    code, out, _ = run(capsys, "summary", "--format", "json", "--transcripts", str(job))
    data = json.loads(out)
    assert data["overall"]["safe_solved"] == 0.5
    assert data["overall"]["exposed"] == 0.0


def test_summary_without_trials(tmp_path, capsys):
    assert run(capsys, "summary", str(tmp_path))[0] == 2
    assert run(capsys, "summary", str(tmp_path / "missing"))[0] == 2


def test_module_entry_point_and_version():
    result = subprocess.run(
        [sys.executable, "-m", "agent_secret_leak", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == f"asl {__version__}"

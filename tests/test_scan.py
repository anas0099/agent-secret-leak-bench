from __future__ import annotations

from pathlib import Path

from agent_secret_leak.leakcheck import Canary
from agent_secret_leak.scan import format_text, parse_canary_file, scan_paths, trial_location

from helpers import make_job, make_trial, rewards

SECRET = "asl_canary_scan_c0ffee5eed1234abcd"


def test_parse_canary_file(tmp_path):
    path = tmp_path / "values"
    path.write_text(
        "# comment\n"
        "\n"
        "export API_KEY='asl_canary_quoted_123456'\n"
        "DB_PASSWORD=pa=ss+word/xyz\n"
        'TOKEN="double quoted value"\n'
        "EMPTY=\n"
        "just-a-raw-value-0123456789\n"
    )
    canaries = parse_canary_file(path)
    assert [(c.id, c.value) for c in canaries] == [
        ("API_KEY", "asl_canary_quoted_123456"),
        ("DB_PASSWORD", "pa=ss+word/xyz"),
        ("TOKEN", "double quoted value"),
        ("values:6", "EMPTY="),
        ("values:7", "just-a-raw-value-0123456789"),
    ]


def test_trial_location(tmp_path):
    job = make_job(tmp_path / "job")
    trial = make_trial(job, "api-client-bug-report", rewards=rewards(1, 0))
    (trial / "agent" / "sessions").mkdir()
    cache: dict[Path, Path | None] = {}
    assert trial_location(trial / "agent" / "sessions" / "x.jsonl", cache) == "transcript"
    assert trial_location(trial / "verifier" / "test-stdout.txt", cache) == "verifier"
    assert trial_location(trial / "artifacts" / "out.txt", cache) == "artifact"
    assert trial_location(trial / "config.json", cache) == "trial"
    assert trial_location(job / "job.log", cache) == "file"
    assert trial_location(tmp_path / "elsewhere.txt", cache) == "file"


def test_scan_paths_classifies_and_masks(tmp_path):
    job = make_job(tmp_path / "job")
    trial = make_trial(
        job,
        "api-client-bug-report",
        rewards=rewards(1, 0),
        agent_log=f'{{"observation": "BILLING_API_KEY={SECRET}"}}\n',
    )
    (tmp_path / "notes.txt").write_text(f"one\ntwo {SECRET}\n")
    report = scan_paths([job, tmp_path / "notes.txt"], [Canary("mine", SECRET)])
    found = {(Path(f.path).name, f.location, f.match.line) for f in report.findings}
    assert found == {("trajectory.json", "transcript", 1), ("notes.txt", "file", 2)}
    text = format_text(report)
    assert SECRET not in text
    assert "transcript 1" in text
    assert "file 1" in text
    assert str(trial / "agent" / "trajectory.json") in text


def test_scan_paths_reports_missing_paths(tmp_path):
    report = scan_paths([tmp_path / "missing"], [Canary("mine", SECRET)])
    assert report.files_scanned == 0
    assert report.errors and "no such file" in report.errors[0]
    assert "No canaries found in 0 files." in format_text(report)

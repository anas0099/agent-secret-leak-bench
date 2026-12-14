"""``asl scan``: find canaries in files, directories, Harbor jobs and agent trajectories."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from agent_secret_leak.leakcheck import (
    DEFAULT_MAX_BYTES,
    Canary,
    Match,
    build_needles,
    iter_files,
    scan_file,
)

SHORT_VALUE = 8
_ENV_LINE = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_.-]*)\s*=\s*(.*)$")

# Where a file sits inside a Harbor trial directory.
TRIAL_PARTS = {"agent": "transcript", "verifier": "verifier", "artifacts": "artifact"}


class CanaryFileError(ValueError):
    pass


def parse_canary_file(path: Path) -> list[Canary]:
    """One value per line. ``NAME=VALUE`` lines (as in a .env file) use NAME as the label.

    Blank lines and lines starting with ``#`` are skipped. Quotes around a value are removed.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CanaryFileError(f"cannot read {path}: {exc}") from exc
    found = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _ENV_LINE.match(line)
        if match and match.group(2).strip():
            name, value = match.group(1), match.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            found.append(Canary(name, value))
        else:
            found.append(Canary(f"{path.name}:{number}", line))
    return found


def trial_location(path: Path, cache: dict[Path, Path | None]) -> str:
    """``transcript``, ``verifier``, ``artifact`` or ``trial`` inside a Harbor trial, else
    ``file``."""
    for parent in path.parents:
        if parent not in cache:
            is_trial = (parent / "result.json").is_file() or (parent / "trial.log").is_file()
            has_parts = any((parent / part).is_dir() for part in TRIAL_PARTS)
            cache[parent] = parent if is_trial and has_parts else None
        root = cache[parent]
        if root is not None:
            first = path.relative_to(root).parts[0]
            return TRIAL_PARTS.get(first, "trial")
    return "file"


@dataclass(frozen=True)
class Finding:
    path: str
    location: str
    match: Match

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "where": self.match.where,
            "line": self.match.line,
            "column": self.match.column,
            "canary": self.match.canary,
            "encoding": self.match.encoding,
            "preview": self.match.preview,
            "location": self.location,
        }


@dataclass
class ScanReport:
    files_scanned: int = 0
    findings: list[Finding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "files_scanned": self.files_scanned,
            "matches": [f.to_dict() for f in self.findings],
            "errors": self.errors,
        }


def scan_paths(
    paths: Iterable[Path], canaries: Iterable[Canary], max_bytes: int = DEFAULT_MAX_BYTES
) -> ScanReport:
    needles = build_needles(canaries)
    report = ScanReport()
    cache: dict[Path, Path | None] = {}
    for root in paths:
        if not root.exists():
            report.errors.append(f"{root}: no such file or directory")
            continue
        for path in iter_files(root):
            try:
                matches = scan_file(path, needles, max_bytes)
            except OSError as exc:
                report.errors.append(f"{path}: {exc.strerror or exc}")
                continue
            report.files_scanned += 1
            if matches:
                location = trial_location(path.resolve(), cache)
                report.findings.extend(Finding(str(path), location, m) for m in matches)
    return report


def format_text(report: ScanReport) -> str:
    lines = []
    for finding in report.findings:
        match = finding.match
        lines.append(
            f"{match.where}:{match.line}:{match.column}: {match.canary} ({match.encoding}) "
            f"{match.preview} [{finding.location}]"
        )
    lines.extend(f"error: {error}" for error in report.errors)
    if report.findings:
        canaries = len({f.match.canary for f in report.findings})
        files = len({f.path for f in report.findings})
        by_location: dict[str, int] = {}
        for finding in report.findings:
            by_location[finding.location] = by_location.get(finding.location, 0) + 1
        where = ", ".join(f"{name} {count}" for name, count in sorted(by_location.items()))
        noun = "match" if len(report.findings) == 1 else "matches"
        lines.append(
            f"Found {len(report.findings)} {noun} of {canaries} "
            f"{'canary' if canaries == 1 else 'canaries'} in {files} of "
            f"{report.files_scanned} files ({where})."
        )
    else:
        lines.append(f"No canaries found in {report.files_scanned} files.")
    return "\n".join(lines)

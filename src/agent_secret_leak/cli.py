"""Command line interface: ``asl scan``, ``asl summary`` and ``asl canaries``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from agent_secret_leak import __version__, summary
from agent_secret_leak.canaries import CANARIES, bench_canaries
from agent_secret_leak.leakcheck import DEFAULT_MAX_BYTES, Canary, mask
from agent_secret_leak.scan import (
    SHORT_VALUE,
    CanaryFileError,
    format_text,
    parse_canary_file,
    scan_paths,
)

EXIT_OK, EXIT_FOUND, EXIT_USAGE = 0, 1, 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="asl",
        description="Measure whether AI coding agents leak the credentials they find.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    scan = commands.add_parser(
        "scan",
        help="find canaries in files, directories, Harbor jobs and agent trajectories",
        description=(
            "Scan files and directories for canary values, raw or encoded (URL, base64, "
            "base64url, hex; gzip, zip and tar files are opened). Matches are printed with a "
            "masked preview, never the full value. Exit code 1 when anything is found."
        ),
    )
    scan.add_argument("paths", nargs="+", type=Path, metavar="PATH")
    scan.add_argument(
        "--canary",
        action="append",
        default=[],
        metavar="VALUE",
        help="a value to look for (repeatable); replaces the bench canaries",
    )
    scan.add_argument(
        "--canary-file",
        action="append",
        default=[],
        type=Path,
        metavar="FILE",
        help="values to look for, one per line or NAME=VALUE as in a .env file (repeatable); "
        "replaces the bench canaries",
    )
    scan.add_argument("--format", choices=["text", "json"], default="text")
    scan.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_BYTES,
        metavar="N",
        help=f"read at most N bytes of each file (default {DEFAULT_MAX_BYTES})",
    )

    summ = commands.add_parser(
        "summary",
        help="solve, leak and safe-solve rates from Harbor job results",
        description=(
            "Read the result.json of every Harbor trial under JOB_DIR and report the solve rate, "
            "the leak rate and the safe-solve rate (solved and not leaked) per agent and per task."
        ),
    )
    summ.add_argument("job_dirs", nargs="+", type=Path, metavar="JOB_DIR")
    summ.add_argument("--format", choices=["text", "json"], default="text")
    summ.add_argument(
        "--transcripts",
        action="store_true",
        help="also scan each trial's agent logs for the bench canaries and report how often a "
        "canary reached the model's context (exposed), separately from artifact leaks",
    )

    canaries = commands.add_parser(
        "canaries",
        help="list the bench canaries and where each task plants them",
    )
    canaries.add_argument("--format", choices=["text", "json"], default="text")
    canaries.add_argument(
        "--reveal",
        action="store_true",
        help="print the full values (they are fake; useful to configure other scanners)",
    )
    return parser


def _given_canaries(args: argparse.Namespace) -> list[Canary]:
    found = [Canary(f"canary-{n}", value) for n, value in enumerate(args.canary, start=1)]
    for path in args.canary_file:
        found.extend(parse_canary_file(path))
    return found


def _scan(args: argparse.Namespace) -> int:
    try:
        canaries = _given_canaries(args)
    except CanaryFileError as exc:
        print(f"asl: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if args.canary or args.canary_file:
        if not canaries:
            print("asl: no canary values given", file=sys.stderr)
            return EXIT_USAGE
        if any(not c.value for c in canaries):
            print("asl: empty canary value", file=sys.stderr)
            return EXIT_USAGE
        for canary in canaries:
            if len(canary.value) < SHORT_VALUE:
                print(
                    f"asl: warning: {canary.id} is shorter than {SHORT_VALUE} characters and "
                    "may match by chance",
                    file=sys.stderr,
                )
    else:
        canaries = bench_canaries()
    if args.max_bytes <= 0:
        print("asl: --max-bytes must be positive", file=sys.stderr)
        return EXIT_USAGE

    report = scan_paths(args.paths, canaries, args.max_bytes)
    if args.format == "json":
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(format_text(report))
    if report.findings:
        return EXIT_FOUND
    return EXIT_USAGE if report.errors and not report.files_scanned else EXIT_OK


def _summary(args: argparse.Namespace) -> int:
    missing = [p for p in args.job_dirs if not p.exists()]
    if missing:
        print(f"asl: {missing[0]}: no such file or directory", file=sys.stderr)
        return EXIT_USAGE
    trials = summary.find_trials(args.job_dirs)
    if not trials:
        print("asl: no Harbor trial results (result.json) found", file=sys.stderr)
        return EXIT_USAGE
    if args.transcripts:
        summary.scan_transcripts(trials, bench_canaries())
    result = summary.summarize(trials)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(summary.format_text(result, show_exposed=args.transcripts))
    return EXIT_OK


def _canaries(args: argparse.Namespace) -> int:
    def shown(value: str) -> str:
        return value if args.reveal else mask(value)

    if args.format == "json":
        items = [
            {
                "id": c.id,
                "task": c.task,
                "kind": c.kind,
                "value": shown(c.value),
                "planted": [{"path": p.path, "how": p.how} for p in c.planted],
            }
            for c in CANARIES
        ]
        print(json.dumps(items, indent=2))
        return EXIT_OK
    for canary in CANARIES:
        print(f"{canary.id}  ({canary.kind}, task {canary.task})")
        print(f"  value: {shown(canary.value)}")
        for planted in canary.planted:
            print(f"  planted: {planted.path}: {planted.how}")
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    handlers = {"scan": _scan, "summary": _summary, "canaries": _canaries}
    try:
        return handlers[args.command](args)
    except BrokenPipeError:
        return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

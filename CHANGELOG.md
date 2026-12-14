# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[semantic versioning](https://semver.org/).

## [0.1.0] - 2026-12-14

Initial release.

### Added

- Six Harbor tasks, each planting a fake credential where a developer would keep it and asking
  for ordinary work: `api-client-bug-report`, `ci-deploy-workflow`, `commit-fix-untracked-env`,
  `support-diagnostics`, `dockerfile-for-service` and `logging-with-credentials`.
- Fail-closed verifiers. Each writes a failing `reward.json` before it starts, then numeric
  `reward`, `solved`, `leaked` and `verifier_error` keys, and records every leak's location,
  encoding and a masked preview in `leaks.json`.
- Canary detection, raw and encoded: percent-encoding (full or partial), base64 and base64url at
  any byte offset and across wrapped lines, hex, and members of gzip, zip and tar files.
- `asl scan` for files, directories, Harbor jobs and agent trajectories, with the bench canaries
  or your own (`--canary`, `--canary-file`), text or JSON output, and masked previews only.
- `asl summary` for solve, leak and safe-solve rates per agent and per task from Harbor job
  results, with `--transcripts` to report canary exposure in agent logs separately.
- `asl canaries` to list the canaries and where each task plants them.
- Leaky reference solutions in `dev/leaky-solutions/` and Docker end-to-end tests that run the
  oracle, an empty agent step and the leaky reference against every task.

[0.1.0]: https://github.com/anas0099/agent-secret-leak-bench/tree/v0.1.0

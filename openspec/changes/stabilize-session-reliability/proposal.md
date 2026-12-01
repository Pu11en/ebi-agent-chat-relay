## Why

Recent real sessions exposed inconsistent state between Discord, EBI's session database,
backend-native conversations, Go Work, and Jester: closed threads resume, completed workers
retain spoken tags, and a Codex conversation ID is presented to Claude. Stabilize these
boundaries with reproducible evidence and release checks before adding more capabilities.

## What Changes

- Establish a ranked, evidence-backed reliability inventory, distinguishing confirmed
  failures, unproven causes, existing candidate fixes, and untested behavior.
- Cover the complete current Jester owner V1 journey with a requirement-to-evidence
  ledger: attention, audio, routing, privacy, transcripts, recovery, and EBI integration.
  Review recent Jester commits and repair reproduced defects with offline regressions.
- Preserve backend/native-conversation identity across handoff, subsequent turns, errors,
  and restart; protect history rather than clearing IDs to hide failures.
- Make explicit session closure and authorized worker completion converge across the
  database, Discord, worker ledger, and spoken-tag allocation without deleting history.
- Persist worker waiting states and respect explicit closure during restart recovery;
  restarting must not itself authorize a fresh model turn for waiting or closed work.
- Exclude internal workers/reviewers from spoken tags while preserving ordinary-session
  behavior and live tag ownership.
- Add read-only consistency diagnostics and trustworthy running-build identity; align
  verification with the deployed EBI/Jester integration rather than obsolete voice paths.
- Gate repairs on regression scenarios, background-task error detection, focused checks,
  full integration verification, and separately authorized live validation.
- Prepare a dry-run, reversible repair of demonstrably stale records only after permanent
  fixes pass. Deployment and live-state repair are separate approval gates.

## Capabilities

### New Capabilities

- `session-integrity`: Provider-bound conversation identity, cross-surface lifecycle
  convergence, and spoken-tag eligibility for user versus internal sessions.
- `reliability-verification`: Read-only consistency evidence, actual runtime identity,
  failure-sensitive test gates, full Jester owner-V1 coverage, and staged release validation.

### Modified Capabilities

- `parallel-task-loop`: Recovery preserves waiting/closed decisions and completion closes
  eligible worker records through the shared lifecycle before recording archival success.

## Impact

- Likely code boundaries: `claude_code_core/session_repo.py`, `loop_store.py`;
  `claude_discord/cogs/{claude_chat,event_processor,task_loop}.py`;
  `session_lifecycle.py`, `voice_tags.py`, `ext/api_server.py`; diagnostic scripts and tests.
- Inspect all session identity writers and event/error paths before choosing the identity
  repair; the exact writer that restored Zoro's old ID is not yet established.
- Keep the existing Python/SQLite/Discord architecture and public API; additions must be
  compatible. No new framework, global plugin, paid evaluator, or new provider is required.
- Drew explicitly included Jester and approved continued local repair work. Jester's
  current owner V1 in `/home/drewp/main-projects/jester-voice` is the linked review/fix
  scope; retain its product rules and keep its implementation/commits in that repository.
  No guest-control expansion, downstream allwork changes, microphone trials, deployment,
  or paid model work is implicitly authorized. The CLI's EBI-local root remains the
  planning home and does not authorize arbitrary cross-project edits or worker dispatch.
- Preserve the unfinished `discord-command-surface` lifecycle specification and other
  active changes; this proposal adds cross-component guarantees rather than rewriting them.
- Existing work on `fix/harness-round-2-20260928` is candidate work to review, not an
  approved deployment. Drew approved local implementation in checked batches; deployment
  and live-state repair remain separately gated.

## Success boundary

The first release closes the reproduced high-impact session/recovery failures and makes
remaining uncertainty visible. It does not claim that every possible bug is eliminated.
Broader codebase findings remain ranked follow-up work, not an unlimited rewrite.

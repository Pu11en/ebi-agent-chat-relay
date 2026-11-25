# Queue replies by default — 2026-09-28

Requested: normal Discord replies wait behind current work. Stop ends the current
turn, then the next waiting message starts; Stop on that turn works independently.
Deploy and push without a separate user test; existing threads must get the change.

Worktree: /home/drewp/.local/state/ccdb/session-wt/queue-replies-20260928
Branch: fix/queue-replies-20260928

Implementation reuses the per-thread lock and existing Stop controls. Both normal
replies and mentions queue, show an hourglass before waiting, and load the latest
saved native session when they start. Shielded waiting prevents cancellation from
cascading between turns. Explicit API interruptions remain supported. No Jester
source files or global harness settings are changed.

Evidence: 8 tests failed before implementation, then 162 focused checks passed.
Added new-session variants and running `make verify` before commit/publication.
Security review found no new subprocess, credential, authorization, or input
boundary. Ruff security scan reports one pre-existing S101 type-narrowing assert,
identical on main; this is not a new security regression. Public imports pass.

Full local verification passed: 6,132 tests, 20 pre-existing/mock/deprecation
warnings, no failures; lint, format and pyright pass. Runtime was 99 seconds.
No paid agents or model tests were launched.

Completed: PR #33 passed both Python CI jobs, packaging/container checks and
CodeQL, then merged to main as 1514f26de05c299ab3e67d8d34e3974fb1caad16.
Main and origin/main match. The relay restarted at 13:24:01 CDT (PID 48325),
logged in at 13:24:04 and synced all 16 commands at 13:24:05. Health returned
`ok` with zero overdue notifications at 13:24:24. The existing running audit
thread resumed with its original native session ID; no thread/history reset.
The service environment imports main's updated ClaudeChatCog, with ordinary
replies no longer requesting interruption and resume_latest enabled.

Verified queue/Stop behavior with local deterministic tests and deployment with
live health/login/command/session checks, not paid Discord prompt tests. Shutdown
printed Event-loop-closed cleanup tracebacks; no such error appeared after the
new process started. Source worktree and all unrelated local files are preserved.

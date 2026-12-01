# Plan: sharper, cheaper Claude sessions in the Discord bot (proposed 23 Nov 2026)

Status: proposed to Drew, not started. Evidence and sources: NOTES.md in this folder.
Work in a worktree under ~/.local/state/ccdb/session-wt/, `make verify` before merge,
merge to local main, restart only via /restart (drains running sessions). No push.

## Phase 1 — fresh-session timing and better handoffs (small, ~45 min)
1. claude_code_core/context_nudge.py: nudge on absolute tokens 150k / 300k / 500k
   (keep % steps as fallback for small windows: whichever comes first).
2. Cold return: if a thread above 150k sat idle > 55 min before this message, run the
   message normally, then offer the fresh session (cache is warm again, so the handoff
   is cheap). Needs the idle gap captured at turn start in claude_discord/cogs/context_nudge.py.
3. handoff_prompt: add "## Tried and failed — don't retry" and ask for file:line in Key files.
Checks: unit tests for nudge_step thresholds, cold-return rule, handoff sections.

## Phase 2 — fewer wasted re-reads and a clean restart button (small, ~45 min)
4. Warn (one line) when /model or the capacity fallback changes model on a thread
   above 150k: the switch re-reads everything uncached. Offer fresh session instead.
5. "Off track — start over" button/command: fresh thread with the original request +
   a one-line lesson, reusing hand_off plumbing (no handoff of the bad path).

## Phase 3 — trim the per-message briefing (medium, ~1 h)
6. Measure current size per section (now ~2.3-2.4k tokens).
7. Rewrite lounge + concurrency text plainly: no MANDATORY/MUST/CRITICAL/⚠️, rules once.
8. Lounge posts: only from sessions in the same folder, or the last 2 hours, max 5.
9. Target about a third of today's size; tests assert key rules still present.

## Phase 4 — needs Drew's OK first (spends tokens or recurring usage)
10. Retro over past session logs (discord-flow-review/PLAN.md) → ranked fix list.
11. Small replay set of past tasks that must pass before briefing/gowork prompt changes.
12. /gowork: 2-3 skeptic checks before a reviewer objection goes back to the worker;
    read-only research map (file:line) handed to planner and workers.
13. Weekly cleanup routine that opens a PR (dead code, duplicate helpers).

## Settings choice (one line, Drew decides)
- Default effort high → medium; keep high for reviews/checks. Via /effort or settings.

## Not doing
- Switching to Claude Code Channels (one desk session, research preview).
- Moving lounge posts out of the system prompt (measured: 52/55 quick replies hit cache).

## Rollout and undo
- Each phase: own commit(s), make verify, merge, /restart, then verify live
  (nudge text in a long thread; briefing size from a live session's command line).
- Undo: git revert the merge commit and /restart.

## Delete candidates (asked by Drew 23 Nov; evidence gathered, nothing deleted)
Live Discord commands (16): cd, cdnew, close, gowork, help, new, restart, search, session,
sessions, settings, skill, stop, stopwork, switch, usage. 21 others are already retired
(incl. /effort and /model), but BackendCommandCog and OllamaCommandCog still load.
Code ~95k lines (+~99k test lines). Unused optional features, approx lines:
- Teams (claude_teams, ext/teams_*, teams_integration) ~5.9k, never configured.
- My AI setup (ai_setup_*, my_ai_setup cog) ~8.8k, one snapshot ever (2026-09-23).
- Cross-agent handoffs ~2.6k, disabled at startup, 1 task ever.
- extensions/harness_audit ~8.3k + feature_workflow ~4.6k, not loaded by the bot.
- DeepSeek/DSH ~1k, GLM route spread across files, Ollama ~0.9k: against Drew's model rule.
- gowork_demo.py 0.8k.
Clutter: ~17 old worktrees (Sept) incl. 4 prunable; .env.bak-* files with old keys;
ZAI_API_KEY and DEEPSEEK_API_KEY still in .env; stale docs (HANDOFF-V4.1.0.md, LOCKIN-AI.md,
REFACTORING_PLAN.md, .cursorrules).
Project AGENTS.md says keep optional features for reuse; deleting needs Drew's explicit call.
Check each worktree for unmerged work before removing; keep branches.

## Additions (Drew asked "what other things should be in the plan", 23 Nov)
Verified facts:
- Every Claude session's environment contains ZAI_API_KEY and DEEPSEEK_API_KEY (only
  runner.py / model_catalog.py read them; nothing strips them). Fix: delete keys + strip
  provider keys a route does not need from child env (project rule: per-process creds).
- main is 52 commits ahead of origin (last push 2026-09-28 per origin/main). GitHub repo
  Pu11en/ebi-agent-chat-relay is PUBLIC: secret-scan the 52 commits before any push.
- MAX_CONCURRENT_SESSIONS: .env says 3, systemd drop-in says 10; load_dotenv does not
  override, so 10 is live. Keep one value in one place.
- capacity_pending_turns: 1557 rows since 2026-09-22 (1398 accepted, 149 expired), never pruned.
- ~/.local/state/ccdb is 13 GB (old gowork/session worktrees).
Planned additions:
A. Strip unused provider keys from sessions (small, do first).
B. Back up: scan then push to GitHub (publishing: needs Drew's OK).
C. Baseline metrics from saved logs before changing anything: tokens/message, cold-cache
   re-reads, "continue"/"is it done" messages, crashes; compare after each stage.
D. Per-session memory cap (systemd-run --user --scope -p MemoryMax per claude child) so one
   session cannot starve the rest; then decide the session limit.
E. Clear status line at the end of each turn: done / waiting on you / stuck because X
   (check what the bot shows today first).
F. Housekeeping: prune finished queue rows; remove old build copies after checking each.

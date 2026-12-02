# Session families — progress (agent notes)

Thread 1577483284689064006 (child of 1577037975026405426). Branch feat/session-families,
worktree /home/drewp/.local/state/ccdb/session-wt/session-families-20261201.

## Built
- claude_discord/session_family.py: child titles "↳ <parent tag>: <short>", children index
  (settings key thread_children:{id}), StoredWrapUpWriter (agent wrap-up kept in
  close_note:{id} until the close finishes), parent/child hints, save-and-close prompt,
  combined summary.
- api_server: spawn with parent_thread_id → ↳ title, meta gets close_on_done (default true
  for children) + title, child added to index. GET /api/threads/{id}/children (?all=1).
  POST /api/threads/{id}/children/close {actor, mode?, wait_minutes?} → each open child gets a
  save-and-close turn; background wait; stragglers closed on the same authority; one
  combined summary delivered to the parent session. POST .../close accepts wrap_up, result,
  and {"done": true} (WORKFLOW_CLOSE_ON_DONE "session-family", only if spawned close_on_done);
  result posted to the parent thread (suppressed during a close-all).
- voice_tags: "↳" in HELPER_TITLE_PREFIXES. lifecycle built with StoredWrapUpWriter.
- Hints: spawn hint (helper semantics, "close_on_done": false opt-out), close hint asks
  for wrap_up, _run_helper adds child/parent family hints (Discord, non-slim, control plane).
- Tests: tests/test_session_family.py (35) + spawn/close hint tests.

## Status
- 1 Dec ~19:10: focused tests green.
- 1 Dec ~19:30: make verify green (ruff, pyright 0, 6509 passed). Security audit: no subprocess/env change; ids, mode, wait, text types+lengths validated; result post has mentions off; summary is labelled helper notes. Close-all interrupts by default; helpers still mid-turn at the deadline are left to close themselves (no archive race). PR opened, not merged, no restart.
- Not merged, no restart. ~/AGENTS.md still says "no automatic report-back" for new
  sessions; update that line after merge (helpers now post one result line).

## Review fixes (follow-up PR, branch fix/session-families-review)
- 1 Dec ~19:05: PR #52 was merged + bot restarted (7:03 pm) before the main session's
  review arrived; fixes go in a follow-up PR from origin/main.
- Helpers are opt-in ("role": "helper" or close_on_done: true) and need goal + done_when
  (one line each, appended to the prompt, stored in meta); plain parent spawns (Lockin
  workers, "start another session" without role) unchanged and not indexed.
- Max 5 open helpers per main session (409); a helper's helper attaches to the main session.
- done close needs proof in result (link, `command`, commit sha with a digit, PR #n,
  "N passed"); otherwise 422, stays open, notice posted to the main thread.
- Results saved on the helper's meta; main hint shows up to 3 helpers closed in the last 24 h.
- Close-all: slot claimed before any await (_family_closing), task ref kept, failures logged
  and posted, actor digits only (<=25); summary to a closed main session is a plain post.
- Close requests read the close-all state before awaiting (race found by tests).
- voice_tags: a main session with open helpers is never "idle" (keeps its tag).
- make verify green; see PR for counts. Not merged; main session merges + restarts.

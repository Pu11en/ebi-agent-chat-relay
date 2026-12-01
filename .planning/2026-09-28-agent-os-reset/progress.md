# Reset planning progress

## Round 1 live — 2026-09-28 12:46 CDT

- Jester explicitly cleared the shared restart/global-reset window in lounge
  2592/2593; /api/sessions showed zero active and queued sessions before both
  controlled restarts. No voice project source was read or changed.
- Activated the checked global rules/configs, archived 64 global skill entries and
  inherited shared memory, removed the global Claude import shim, and changed the
  private instance to Claude/Codex/GLM plus the manual-only restart cog.
- All 24 activation assertions pass. Codex native and Discord app-server metadata
  each show 16 repo and 6 system skills, zero optional user/plugin skills, no errors.
  Discord Codex adds project trust records automatically; behavioral settings match
  native Codex, but the files need not be byte-identical. This benign metadata
  difference initially failed the overly broad activation assertion and was narrowed.
- PR #31 merged by the normal protected squash route; main and annotated v4.2.0
  both resolve to 4e0178e27c2138528d071e714fea205020a79dac on GitHub. Final main CI
  and CodeQL pass. An unrelated Dependabot package-update job failed; no blanket
  claim that every GitHub automation is green. CodeRabbit paused on this PR.
- Local old main retained as recovery/main-before-v4.2.0-20260928; no branches or
  worktrees deleted. User's untracked files untouched. The release copy and main
  were verified to have identical trees before removing the development pointer.
- Installed package is 4.2.0; only that editable package changed during offline
  sync, no dependency versions changed. Final service PID 417499, source main,
  startup log Code at 4e0178e, Discord logged in and synced 16 commands at 12:46:39.
  Health recovery timer restarted. API remains bound to 127.0.0.1:9876.
- A read-only Discord check first hit urllib User-Agent 403; aiohttp with proper
  bot User-Agent returned all 16 commands. Guild integrations: drewai, david,
  I mac codex; webhook names crane and Captain Hook. These remain untouched.
  Member enumeration is still genuinely forbidden (403), not a complete bot census.
- Archived settings include secrets and stay private. No paid model generation
  test, extra implementation/review agent, new framework or automatic optimizer.
  Existing unrelated gowork workflows resumed on their own after startup; they
  were not started as reset testing and were not changed or cancelled.
- Full inventory, rules and remaining limitations are in round-1-inventory.md and
  printed in the final terminal reply. This ends the first round, not all future
  improvement or all-history auditing.

## Release checkpoint — 2026-09-28 12:33 local

- Release branch `fix/harness-round-1` now at `5096cb8`, pushed to draft PR #31.
  Includes Jester main through `e1a0f9b`, plus cached subscription GLM discovery.
- GLM discovery: eight tests failed first, then passed; fixed test environment
  isolation for ZAI/DeepSeek credentials after an existing switch test picked up
  the host's real metadata catalog. No model generation was called.
- Latest full verification: 6,121 tests pass, 18 warnings; existing async-mock
  teardown warnings remain. After integrating Jester's two API commits, 135
  focused API/journal tests pass and lint, formatting and pyright pass.
- Security check's S310 finding is the existing urllib Request constructor;
  new GLM lookup uses a fixed HTTPS endpoint and never logs exception contents.
  Scoped remaining security lint passes. No unsafe shell/prompt handling added.
- First PR revision passed all protected checks; updated revision reruns CI.
- Global candidates still NOT activated. Skills/memory still in original places.
  Sixteen loose root files already archived, recoverably, as documented below.
- Jester reloaded EBI again at 12:26 and continues work; owner plus a gowork worker
  are active. Waiting for an actual safe idle boundary, not overriding their work.
  Coordination requests are in lounge 2582, 2584, 2585; root is a native terminal
  session and therefore not represented in /api/sessions.
- Existing runtime timers: EBI health recovery every ~2 minutes, a separately
  authorized invited-admin grant poll every minute, and launchpad cache cleanup.
  The health script's old temporary restart target is absent, so it falls through
  to health checking. No timer changed. These must be disclosed, not called absent.
- Existing Dependabot moderate PyNaCl/libsodium alert remains open (lock 1.5.0,
  patched PyNaCl 1.6.2); no broad dependency PR was merged or voice code altered.

## 2026-09-28 — planning-only mode selected

- Drew answered D to: plan everything first, with no changes yet.
- Recorded the choice in existing durable preferences and opened a dedicated
  coverage checklist, evidence summary and progress note.
- Reused prior findings; did not launch another full audit or duplicate research.
- Main tracked-code diff was empty before these notes; existing untracked files remain untouched.
- Did not change the live bot, configurations, skills, tools, worktree pointer,
  existing plans, active-plan pointer, hooks or agent execution settings.
- No install, removal, restart, publishing, extra agent, or paid model call.
- Initial next question concerned memory carryover; superseded by the later
  clean-start decision below, not an outstanding choice to repeat.

## 2026-09-28 — latest requirements and research checkpoint

- Settled: start empty; explain each proposed addition/carryover separately;
  shared personal preferences, project-scoped notes, prefer native AGENTS.md.
- Latest explicit change: retire DSH itself while retaining GLM subscription access;
  earlier instruction to keep DSH is superseded. No running setup changed.
- Z.ai documents GLM through both Claude Code and Codex; exact account and chosen
  route remain untested. Z Code is optional, not a required third harness.
- Filename-only inventory found Claude, two Codex homes, and compressed DSH history;
  no full-history scan or root-cause review has happened yet.
- Recorded /switch's 25-choice early return as S01 with source evidence and a
  proposed completeness check; no runtime reproduction or patch.
- Added R01–R08 requirement IDs and audit coverage/evidence/status/check conventions
  inside the existing plan; no new tracker, hook or automatic workflow installed.
- Hindsight evaluation remains a pending decision; no import or installation.
- Only planning/preference notes changed; no paid calls, extra agents, source edits,
  installs, bot restarts, deletions, active-pointer changes or publishing.
- Next recommendation: first bounded history-audit batch, then explain one
  evidence-backed issue at a time; keep remaining requirements visible and open.

## 2026-09-28 — all four tracks, first bounded audit batch

- Drew chose all four tracks; recorded that scope without authorizing fixes.
- Read all 339 saved thread metadata records and scanned events in 24 matched
  non-voice/Jester transcript files; full-history/semantic review is incomplete.
- S02 reproduced locally: the live Codex handoff reader returns zero messages for
  two real transcripts containing user and assistant response_item messages.
  Existing test fixture covers an older event_msg format only. No bot/model call.
- E01: journal has four historical Codex invalidated-login error events; current
  login health and initiating cause not established. Tool errors are candidates,
  not automatically product defects; generic numeric rate-limit matches discarded.
- F01: 88 missing non-voice/Jester directory paths belong to CLOSED sessions,
  mostly old gowork copies. Do not report 88 broken active sessions; reopen and
  actual wrong-save behavior remain to trace.
- A01: project hook definitions point to a nonexistent old author's directory;
  actual hook invocation unverified. All 10 saved scheduled jobs were disabled.
- DSH ccdb-* IDs do not match the first filename index; missing mapping is an audit
  limitation, not proof of lost transcripts. No investigation of parked voice work.
- Recorded evidence, scope limits, next checks and all 24 sampled IDs in findings;
  did not install an audit tool, change the bot/config, use extra agents or spend
  on additional model calls. User-facing output stays short instead of echoing
  the skill's full Markdown dump, per Drew's communication requirements.
- Next: explain S02 in plain English and continue the agreed read-only audit in
  bounded batches; implementation requires a separate decision.

## 2026-09-28 — priorities corrected; original Ebi checked

- Drew wants the main plan centered on token efficiency, effective coding behavior,
  overengineering and clean project organization; routine bugs should not become
  repeated planning questions. S02 remains unfixed but no longer leads the reset.
- Recorded that Control Center root chats are legitimate; project-bound outputs
  should default inside their project. /gowork repair/design is a separate session.
- P01: traced a real root-level report write to an agent already working inside
  the bot project; this is output placement, not proven folder-binding failure.
- T01: measured 1,005 words in the live lounge instructions alone; documented bot
  injection and separate shared/project instruction sources. No savings estimate.
- U01: pinned upstream and compared seven files; inherited lounge overhead, old
  personal hook paths and the same Codex reader show that copying upstream alone
  is not a reliable reset. Local folder/worktree improvements must not be lost.
- Updated R03 and added R09–R11; original comparison and evidence are kept in the
  existing planning files, not a new app/framework. No files moved or deleted,
  no code fixed, no runtime changed, no additional agents or paid model tests.
- Next bounded work: map effective bot/AI instruction inputs and classify the root
  entries by actual ownership/use, then propose the smallest coherent setup with
  before/after checks. Do not resume the small-bug question loop.

## 2026-09-28 — actual instruction footprint and project-list clutter

- Continued the agreed bounded read-only audit; no additional agents or model tests.
- P02: classified root metadata and verified nine linked git worktrees belonging
  to four owning repositories, plus three aliases. These are not deletion targets;
  runtime/active-use checks would be required before any later move or cleanup.
- Traced separate two-level /cd discovery and one-level project picker discovery;
  neither discovery path groups copies/aliases by owning project. Actual rendered
  Discord menus were not tested; favorites/hidden metadata can alter them.
- T02: the saved ordinary Claude cleanup-planning session offered 88 skill names
  in a 4,300-word listing, recorded four instruction files, and a 2,162-word bot
  context block. Availability is not invocation; words are not billed tokens.
- Two worker snapshots were labeled as non-comparable historical footprint
  examples, not used as ordinary-chat baselines or to investigate /gowork internals.
- Updated existing planning notes only. No bot/source/config changes, installs,
  deletions, file moves, restart, pointer change, paid calls or publishing.
- Next bounded planning outcome: recommend the minimal shared always-loaded
  instructions, one component at a time, then select tools and project organization;
  preserve unreviewed inventory and unresolved findings without declaring them fixed.

## 2026-09-28 — requested goal-led improvement rounds

- Drew proposed a repeating cycle: clearly establish the goal, make a useful round
  of improvements, use the bot for days, and evaluate later in a fresh session in
  this project. He should not need to articulate or diagnose every failure himself.
- Drafted a concrete outcome and five success dimensions: useful checked work,
  less waste, organized projects, consistent working rules and an understandable
  selected setup. Final user confirmation of the wording remains open.
- Added R12 and a lightweight round record/review contract to the existing plan;
  no new platform, background optimizer, hook, telemetry export or paid evaluator.
- Each round needs a known running setup and usage window, bounded cheap local
  evidence, small checked changes, ordinary use, and a comparison that can say
  improved/unchanged/worse/unknown. Useful outcomes outrank raw token reduction.
- Clarified that an exhaustive inventory need not block every future bounded round;
  unreviewed components remain explicitly open, not silently approved or removed.
- Updated the existing memory note only with this preference and project pointer;
  detailed experiment records remain project-local. No runtime/source changes.
- Next: confirm the outcome in plain English, then define the first bounded round
  under the existing permission boundaries; implementation has not begun.

## 2026-09-28 — implementation approved; Jester boundary and first isolated slice

- Drew confirmed the goal and said "yes go", requiring Claude Code review before
  a coordinated restart and tagged publication to main. Previous planning-only
  restrictions no longer block this bounded implementation; no review has run yet.
- He clarified that old voice is archived and another session is building Jester
  Voice; do not interfere. Read coordination metadata rather than voice contents.
- Live sessions confirmed Jester and another project running. Jester owns shared
  EBI API/chat/task-loop/voice-label changes. Posted lounge boundary note 2567.
- Created fix/harness-round-1 at 9238e89 in the isolated session-wt directory;
  separate test dependencies came from the offline cache, not the running venv.
- First slice touches lounge.py, cross_backend_handoff.py, their tests and a
  Claude review note; no shared API/chat/routing file or global config was changed.
- RED: five failures / 49 passes; then 54 passes. Added malformed-field coverage,
  reproduced its failure and fixed it before the final complete verification.
- Lounge empty-message prompt: 1,030 -> 330 words (not total tokens or savings).
  Authenticated coordination examples remain; automatic-push advice is removed.
- Codex reader now handles response_item plus event_msg; two real historical
  files formerly yielding empty handoffs return 3,753 and 6,843 bounded characters.
  No transcript contents were copied into source and no model was called.
- Final make verify: formatting/lint/type checks pass; 6,072 tests pass in 105.22s;
  20 warnings plus an unchanged-path CollisionWatchCog mock teardown exception.
  Baseline attribution of warnings is not established. Targeted security lint and
  diff whitespace checks passed. Exact source/test diff reviewed by this agent.
- Full review briefing is docs/harness-round-1-review.md in the isolated branch;
  it records limitations, remaining scope and the runtime integration caveat.
- Nothing activated, restarted, pushed or tagged; no additional agent launched.
  The running DSH stop fix must survive later integration, and Jester's changes
  must be reconciled before any shared restart. Folder discovery is deferred at
  this coordination boundary, not declared fixed; the broader reset remains open.
- Saved the five-file slice as local commit 072b98d; worktree clean. Public API
  import check also passed. Commit hook printed a missing Lefthook-config notice
  but the commit succeeded; the explicit make verify and security checks above
  were run independently, not inferred from that hook.
# 2026-09-28 hands-off release continuation

Latest checkpoint: 15ebd48 is the clean v4.2.0 release candidate, combined checks
6112 tests passed/18 warnings, lint and pyright clean. GitHub main is protected:
PR required (0 human approvals), five checks required, enforce_admins=true.
Use ordinary PR/merge, never bypass protection. No push/restart yet.

Sixteen old loose visible root files have now been moved byte-for-byte into the
private recovery directory's root-files/ (hashes checked before/after); no visible
loose files remain. No project folder or worktree was moved. Includes the old
absolute-path realpage serve script/log; no systemd/autostart reference found.
RECOVERY.md lists exact names and restore conditions. Globals still candidates.

Native candidate Codex app-server reports 0 enabled plugin skills, 0 discovery
errors, 64 existing standalone global skill entries, 16 repo and 6 system skills.
Archiving globals still waits for a safe shared boundary. Project instructions
inventory: 24 AGENTS-only, 9 identical pairs, 4 differing pairs (channel-brains,
youtube-money, hyperframes, peter-bot), 2 CLAUDE-only (preview-hair, discord-control).
Candidate Codex uses CLAUDE.md only as fallback for legacy projects; do not claim
all projects' old instruction content was unified. EBI itself is now AGENTS-only.

Discord read-only inventory: guild LOCKIN AI, 19 channels, 4 roles, 16 registered
commands. Bot member enumeration denied 403; no claim of exhaustive other-bot
inventory. Eight stored scheduler jobs all disabled. Jester still active and
reloaded itself at 12:04; native work does not appear in /api/sessions, clarified
in lounge 2582. Its latest update 2581 continues owner control work. Lounge 2583
explains my two type-only API fixes (callback partial, cog annotation).

- Latest user removes Claude review; finish, restart safely, publish main/tag, full
  terminal inventory and global instructions. No paid model tests or extra agents.
- First slice 072b98d; second slice f1b27d8 (GLM through Claude Code, route allowlist,
  fair /switch, project/worktree discovery, short file briefing, real AGENTS.md).
- TDD: 6 GLM/menu tests red then green; worktree classification red then green;
  compact output-folder briefing red then green. make verify: 6082 pass/18 warnings,
  lint/type checks clean. Additional 101 focused tests pass. Security scan only
  pre-existing assert findings; ignoring S101 passes. No new unsafe subprocesses.
- Integrated current main through a3bb9d0 (Jester's API/chat changes), plus saved
  DSH stop fix d7439f1 -> b094ca7 and inventory fix 44e848e -> 1224895.
- Private recovery directory: /home/drewp/.local/state/ccdb/harness-reset-20260928.bRR5G9.
  Existing global rules/configs and instance .env copied there with original paths.
  AGENTS.next.md, claude-settings.next.json, codex-config.next.toml are CANDIDATES,
  NOT ACTIVE. No skills/memory moved yet; no runtime pointer/restart/push changed.
- Claude 2.1.283 natively supports AGENTS via agents-md@builtin instructionFiles
  claude-md-and-agents-md, including Z.ai (official memory docs). GLM official
  endpoint https://api.z.ai/api/anthropic; existing ZAI_API_KEY present, no generation
  tested. Codex 0.157.1 app-server skills/list works offline/no model: 16 repo skills,
  6 system skills plus many optional user skills/plugins. Claude plugin list shows
  cowork-plugin-management@synced enabled; planned disable, retain native AGENTS.
- Global Claude autoMode.environment is contaminated by realpage/PropertyStack facts;
  candidate clears it. Eight persisted scheduler tasks are all disabled (tasks.db).
- Existing harness auditor refused to emit a bundle (credential-shape guard); no
  secret-containing report published and no bypass. Use metadata-only inventory.
- Lounge 2574,2577,2578 coordinate with Jester (thread 1553899450227757156); still
  running at last check. Need restart-safe boundary; no fabricated sender thread.
- Remaining: finish integrated tests, inventory/baseline/recovery notes, activate
  recoverable minimal globals at safe boundary, instance settings and saved defaults,
  version/tag, final integration, live restart/health and main publication.

## 2026-09-28 — Round 2 early session review

- Drew requested the planned evidence review and another improvement iteration.
  Frozen window: v4.2.0 activation at 12:46 through 18:51 CDT, only about six
  hours rather than the intended several days; conclusions are labeled accordingly.
- Reviewed 12 recent Discord session rows, 20 Codex rollouts, 74 started turns,
  1,273 tool calls, 1,456 model steps, 658 recent Discord messages, service logs,
  live runtime identity and focused checks. No paid evaluator or extra agent.
- Useful work and project routing held up, but execution was wasteful: about 171M
  processed tokens, 98% cached input, were reported in the window. Two long threads
  dominated; one three-minute read-only review used 18 calls and about 710k tokens,
  including nine one-second pytest polls. These are usage counters, not a bill.
- Confirmed 34 sampled false-stall posts, blanket restart prompts that made agents
  seek approval again, one ephemeral localhost handoff, evidence-level overclaiming,
  stale pre-release worktree instructions, and absent running/on-disk build identity.
- The running service includes the empty-thread change but predates the voice-tag
  fix. Current HEAD is not ready to restart: 3 focused API tests and 2 ruff lines fail.
- Compared the method and next design against official OpenAI eval guidance,
  SWE-agent trajectories, Inspect AI eval logs, and Alibaba OpenCodeReview's
  deterministic-selection/trace-analysis approach. No framework installation.
- Full evidence, limits, finding IDs, checks and the recommended bounded slice are
  in `round-2-early-review.md`. Runtime fixes wait for the active Jester EBI claim;
  planning notes were the only files changed in this checkpoint.
- First implementation slice is isolated on `fix/harness-round-2-20260928` at
  `17c65de`: once-per-turn stall text, authority-preserving restart prompts, and the
  existing voice-tag test/format repair. Five behavior tests were red first;
  `make verify` then passed Ruff, Pyright and 6,137 tests. No merge or restart while
  Jester's overlapping EBI claim remains active.
- R2-S01 added after Drew surfaced the voice-pool failure. Live EBI data has 17
  lifecycle-open rows; direct Discord API checks confirm 15 are archived Go Work
  workers and only Jester/Audit are non-archived. Eight workers hold eight of ten
  tags. Root cause is task-loop direct archival without session closure. No records
  were changed: next code slice is explicit non-addressable worker classification,
  terminal lifecycle closure, then bounded reconciliation of those 15 rows.

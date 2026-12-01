# DrewAI clean-reset planning

## Active authorization — 2026-09-28, supersedes earlier gates below

Drew removed the Claude-review gate and explicitly authorized hands-off completion,
inexpensive offline verification, coordinated live restart, publication to main and
a release tag. Do not wait for routine answers. Preserve Jester Voice and its shared
EBI changes; do not spend on model tests or extra agents. Earlier planning-only and
review-required statements below are historical, not active blockers.

This round's small implementation outcomes:
- [x] Shorten lounge instructions and repair modern Codex handoff reading (072b98d).
- [x] Use one compact AGENTS.md rulebook; recoverably retire inherited global noise.
- [x] Offer Claude/Codex/GLM clearly, with GLM using an existing harness.
- [x] Keep new working copies outside project root and improve folder discovery.
- [x] Produce a redacted full inventory and reusable cheap audit baseline.
- [x] Integrate concurrent fixes, run offline checks, coordinate restart and verify health.
- [x] Publish the tested main release and tag; print inventory and global rules here.

No deleted project/history/account data; Hindsight is deferred, not silently installed.
The user accepts normal-use observation over subsequent days, not a no-bugs guarantee.

Check: test -s .planning/2026-09-28-agent-os-reset/task_plan.md && test -s .planning/2026-09-28-agent-os-reset/findings.md && test -s .planning/2026-09-28-agent-os-reset/progress.md

This is the goal/inventory record, NOT an executable /gowork build plan.
The check above checks document presence only, not the bot or the plan's completeness.
Try: use DrewAI normally in a fresh Discord project thread.
Open: Discord; no new dashboard or application was installed.

## How to try it

1. Open a fresh session inside an existing project folder; its files should stay there.
2. Open /switch and filter by Claude, Codex or GLM; old DSH/local options are hidden.
3. Ask a normal small question; replies should be concise without forced questions.

## Goal

Confirmed outcome (Drew: "yes go"): Discord is a simple, dependable
place to get work done, where the selected AI follows the same working preferences,
produces correct, checked results in the right project, needs less correcting and
re-explaining, and wastes less time and context, with only additions Drew understands
and has chosen. Consistent preferences do not mean identical capability across models.

This is an ongoing improvement goal, not a promise of a perfect one-time reset.
Cover all custom behavior, not just skills. Preserve the working setup while
planning; prefer fewer moving parts, not a new bundle of unchosen tools.
The proposed setup starts empty: no existing customization or memory is carried
forward by default. Each proposed addition or carryover is explained and discussed
with Drew separately; existing project files and history are not deletion targets.

## Current phase

Round 1 is live as v4.2.0, main commit 4e0178e, PR #31 merged. The service was
restarted from main at 12:46 CDT with no active sessions, and the development
pointer is archived. Health, Discord reconnect/16 commands and 24 activation
checks pass. Full inventory is round-1-inventory.md beside this file. The broader
historical audit and other-project migration are not declared complete.

## Next step

Use the bot for several days, then open a fresh session in this project and compare
ordinary work against the goal and the round-1 inventory. Start with a bounded
sample of recent turns, actual errors, context usage where recorded and misplaced
outputs. Do not add a memory service, paid evaluator, new skill bundle or automatic
optimizer by assumption. Hindsight, old project-rule differences, the remaining
dependency alert and unreviewed historical sessions stay explicit follow-ups.

Agent owns the technical recommendation, using existing setups and official docs;
Drew should not be asked to design the harness or approve a plan for every small bug.
Latest priorities: token efficiency, effective agent behavior, a coherent minimal
configuration and a clean list of real project folders. Trace clutter producers
and unnecessary context first; /gowork belongs to another session.
Compare our additions with the original Ebi relay, preserving useful upstream
mechanisms without assuming upstream is bug-free or suitable unchanged.
First audit: 339 thread metadata records and 24 transcript event scans. S02 remains
a maintenance finding, now repaired in the isolated first slice, not the
centerpiece or a user-observed switch failure; review and activation remain open.
Drew now allows straightforward local bug fixes without per-bug planning questions;
the first saved slice is 072b98d on fix/harness-round-1. Keep causes separate from hypotheses and
measure benefits rather than equating fewer lines or tokens with better behavior.
Hindsight evaluation remains undecided, not approved by the latest topic change.
Prefer AGENTS.md without CLAUDE.md; actual session loading remains untested.
Latest bounded evidence: T02 confirms 88 offered skill descriptions and a separate
bot instruction block in one saved ordinary Claude session; P02 identifies nine
linked working copies, three aliases and inconsistent folder-discovery semantics.
Next recommendation to explain: the minimal shared always-loaded rule set, before
choosing optional skills/tools. No baseline has proved token savings yet, and no
working copy is approved for deletion or relocation.

## Boundaries and settled decisions

- Historical: Drew selected D to plan first; "yes go" now authorizes the first
  implementation round in this normal session. Do not re-ask work mode.
- Later clarification permits straightforward local fixes for verified bugs without
  per-bug planning questions. Broad reset, installs, removals, live activation and
  publishing are not thereby approved; this pass focuses on diagnosis and design.
- Discord is Drew's main agent interface, for his own work.
- Drew answered 'all' to the four audit tracks: recurring session failures, wrong
  folders, lost switch context, and unwanted tools/automation. Cover all four;
  do not make him choose a subset. This is read-only audit scope, not fix approval.
- Keep planning for Claude Code, Codex and GLM; Drew now explicitly wants to retire
  DSH itself, superseding the earlier requirement to keep it for GLM. Preserve its
  history and current operation until an approved replacement is tested.
- Prefer GLM inside an existing harness over adding Z Code; provider selection must
  be per session, preserve existing subscriptions, and not redirect other threads.
- /switch should expose all configured, usable Claude/Codex/GLM choices without
  requiring Drew to know backend names; inaccessible choices need an explanation.
- Aim for shared instructions and skills; verify each harness's loading behavior.
- Prefer no CLAUDE.md in the rebuilt setup; use native AGENTS.md support where
  verified and report any genuine incompatibility instead of silently adding a second rulebook.
- Empty starting inventory: nothing inherited without discussion, including old memory.
- Hindsight is a candidate, not an approved installation; automatic history import
  or a blanket native-plugin installation would violate the clean-start requirement.
- Project-specific notes should belong to their project; personal preferences stay shared.
- Control Center general chat may legitimately use /home/drewp/main-projects;
  that cwd alone is not a routing bug. Inside a chosen project, default outputs
  belong with that project rather than becoming loose sibling files.
- Drew delegates technical setup choices to the agent: prefer existing implementations
  and official principles, explain recommendations, and ask only genuine owner questions.
- Proposed operating preference: full permissions and fast work, with automated correctness
  checks rather than added permission prompts; no live permission change is authorized.
- Question style decided: prefer simple yes/no; use multiple choice when genuinely
  useful, without a mandatory four- or five-option menu. Recorded as a requirement;
  canonical instructions and the one-question skill are not changed yet.
- Proposed switching continuity: recent messages plus decisions and unfinished work.
- Legacy voice is archived according to Drew; Jester Voice is actively being
  built by another session. Neither voice implementation belongs to this round.
  Shared EBI API/chat/routing files and restart/release work require coordination.
- /gowork repair/design is explicitly for a separate session; do not investigate
  its internals here. Visible leftover copies may be classified, not removed.
- Docker belongs to another session; WSL troubleshooting and clean Zed setup are excluded.
- No blind deletion or new tool/skill/plugin installation, paid model tests, or
  extra implementation agents. Isolated offline test dependencies are allowed as
  a normal implementation step; no shared environment changes. Restart/publication
  remain behind the requested Claude Code review and cross-session coordination.
- Do not treat unknown usage as proof something is unused.
- Do not change the live worktree pointer or activate the separate saved viewer fix.
- Preserve unrelated changes and other sessions' planning files.

## Phase 1 — facts and coverage (in progress)

Each unchecked item is one bounded, approximately 15–30 minute read-only planning task.
Split it again if evidence collection will take longer; never make this a single full audit run.

- [x] Record full-reset scope, exclusions, and planning-only mode.
- [ ] Record what must be preserved: project files, session history, accounts, saved notes and settings; agree a later recovery approach without making backups yet.
- [ ] Inventory shared and per-project instructions, injected prompts, memory and automatic instruction-loading hooks; show conflicting rules separately.
- [ ] Inventory skill sources and duplicates across harnesses; separate discoverable descriptions from actually invoked skills.
- [ ] Inventory MCP connections, plugin bundles and tools, including their permissions and any automatic network activity.
- [ ] Inventory Discord bot add-ons, event listeners and commands; distinguish registered, enabled, and observed-running features.
- [ ] Inventory buttons, menus, notifications, automatic thread changes and other visible custom behavior.
- [ ] Inventory server-level dependencies: other bots, channels/categories, roles, permissions, webhooks and integrations, to the extent read-only access permits; label access gaps.
- [ ] Inventory scheduled jobs, background loops, startup actions, triggers and update/restart automation; record which can spend money or publish.
- [ ] Trace session creation, resuming, stopping and switching AI; check handoff sources and what is lost, without live model calls.
- [ ] Inventory project discovery, folder/worktree creation, branches, generated files, logs and retention rules; record ownership before recommending cleanup.
- [ ] Inventory runtime/configuration sources, credentials references and dependencies, without exposing secrets or investigating excluded infrastructure.
- [ ] Build a session-history coverage inventory: roots, formats, date range, unique session IDs, Discord mapping, subagents, duplicates and unreadable/missing records; metadata only first.
- [ ] Scan one bounded history batch locally for structured errors, retries, interrupted turns, corrections and path/handoff clues; count scanned/skipped records, no paid model pass or uploads.
- [ ] Review the first batch's strongest candidates plus a small unflagged sample, citing exact events; separate symptom, suspected cause, verified cause and already-resolved incidents.
- [ ] Define subsequent 15–30 minute batches until all available in-scope history is accounted for; report sampling limits and exclusions rather than claim every failure is detectable.

For each component record: plain purpose, source, configuration/activation evidence,
observed usage or unknown, dependencies, permissions/side effects, recommendation,
and Drew's decision. Source code existing is not evidence a feature runs.

## Requirements register — design only, none implemented by this plan

- R01 — Start with no inherited customization: approved direction; completion needs
  a visible list of every included component and its individual decision.
- R02 — Same short instructions across selected AIs, preferably AGENTS.md only:
  approved direction; completion needs an instruction-loading check per harness.
- R03 — Correct project folder and project-only notes: approved direction;
  Control Center root chats remain allowed; project-bound outputs stay with that
  project. Trace file provenance, distinguish real projects from support/temporary
  folders, and check creation, resumption and switching without blind cleanup.
- R04 — Retire DSH, retain GLM subscription access through an existing harness:
  latest approved direction; exact integration proposed, account eligibility and
  runtime compatibility unverified, no migration approved.
- R05 — Complete, simple /switch choices and reliable conversation continuity:
  requested; completion needs catalog-coverage, per-thread provider isolation,
  correct folder, and recent-messages/decisions/unfinished-work handoff checks.
- R06 — Cheap evidence-based audit of available session history: requested;
  first 24-file event scan and 339-row metadata inventory completed; semantic review,
  DSH identity mapping, older/unmatched histories and complete coverage still open.
- R07 — Hindsight: candidate only; fresh project-scoped evaluation is undecided,
  with no old imports, automatic surveys or new model spending approved.
- R08 — All other custom Discord behavior: full Phase 1 inventory remains open,
  not silently omitted because attention shifted to models or session history.
- R09 — Reduce wasted context/tokens: current top priority; inventory what the bot,
  shared rules, project and tools actually load, separate cached/uncached usage
  and unknowns, and propose removals without sacrificing useful behavior.
- R10 — Effective, coherent coding behavior with fewer moving parts: one owned
  rule set, project-scoped context, selected tools, and checks for correct output
  locations, completed work and retries/rework. No paid benchmark is approved.
- R11 — Compare against original Ebi: identify inherited versus local behavior,
  use supported extension/configuration points, and minimize changes supported
  only by ad hoc instructions. Do not assume a fresh upstream copy eliminates bugs.
- R12 — Iterative improvement across fresh sessions: newly requested; keep an
  explicit goal, stable evidence/checks, round boundaries, changes and decisions
  in this project, compare ordinary use after each round, and carry open work
  forward. No autonomous optimizer, scheduler or paid evaluation is implied.

For every discovered issue, record a stable ID, affected requirement(s), exact
session/event or source evidence, confidence, status, next bounded task, and a
check proving the eventual fix. A discussion or code change alone is not 'done'.
Reconcile every approved requirement against a passing check or an explicitly
deferred/open item before declaring the reset complete. No guarantee of zero misses.

Use this conversation to coordinate decisions; later approved implementation can
use fresh small sessions briefed from these notes. Do not launch those sessions,
/gowork or additional agents during planning. No new tracking app is required.

## Recurring improvement rounds — proposed working agreement

Drew wants to use the bot normally for a few days between rounds, then open a new
session in this folder to review it. He need not diagnose failures, write a test
plan, or explain every possible improvement in advance. The agent owns evidence
collection, engineering recommendations and checking its work; Drew judges whether
the real experience is better and settles genuine preference choices.

### What better means

- Useful results first: sampled tasks meet their request and relevant checks,
  with fewer avoidable corrections, repeated explanations and failed attempts.
  An intentional stop, exploration, or unrelated provider outage is not automatically
  a harness failure. Record cases and denominators, not an invented quality score.
- Less waste: compare available completed-turn usage, cache reads/writes, repeated
  tool attempts and elapsed time for similar tasks on the same AI/setup. Separate
  native base, shared, project, bot and tool context; missing measurements remain
  unknown. Do not equate fewer words/lines with cheaper or better completed work.
- Organized projects: project-bound outputs land in their project by default,
  project lists distinguish working copies/aliases, and project knowledge does not
  leak into unrelated sessions. Root Control Center chat remains legitimate.
- Coherent behavior: selected Claude/Codex/GLM routes receive the agreed rules
  and appropriate project context; switching/resuming retains what is necessary.
  Verify actual loading and behavior, not merely matching filenames.
- Understandable setup: every active customization has a plain purpose and a
  recorded decision; no unrelated always-loaded extras or unexplained automation
  are added. Preserve useful capability rather than optimize a component count.

### One round, from evidence to everyday use

1. Recover this goal, the latest completed round and unresolved findings; recheck
   the actual running code/configuration because other sessions may change them.
   Record the date/window, runtime source/version and relevant redacted config
   inventory so later evidence can be attributed to the setup actually used.
2. Use cheap local evidence first: existing session records, read-only database
   queries, source/config inspection and targeted offline regression checks.
   Bound history batches, include ordinary successful cases, and state coverage,
   exclusions and uncertainty. Inspect behavior as well as logged error counts.
3. Choose the highest-impact evidenced changes for a manageable round; tie each
   to a goal, expected improvement, check and recovery path. Break implementation
   into 15–30 minute tasks, one cause or inseparable dependency group per task.
   Finish required scope/owner decisions, not the entire universe of audit work.
4. Once that implementation scope is authorized, implement and check the tasks,
   preserving before/after evidence and distinguishing locally saved, tested and
   actually active changes. Existing activation, spending and publishing rules
   still apply; no blanket new approval gates for routine in-scope engineering.
5. Drew uses the activated setup normally for a few days; no mandatory diary or
   daily testing chores. Record the activation time and changes by other sessions
   when known. Do not install surveillance, export transcripts or call new paid
   evaluators just to support the review.
6. In a fresh session here, inspect the new usage window against the same goals
   and relevant earlier evidence. Report improved, unchanged, worse or unknown;
   observational differences are not proof of causation. Keep useful changes,
   propose recovery for regressions, and select the next bounded round.

No arbitrary percentage savings or fixed number of bug-free days is promised.
A cheaper setup that produces worse work fails the goal. Small repeatable checks
should accompany fixes so later simplification does not quietly undo them.
Hindsight and new evaluation products remain optional, separately chosen additions;
neither is needed merely to remember this plan or begin comparing existing records.

### Continuity without a new platform

Keep the goal and scope here, source evidence in findings.md, and a compact round
record in progress.md: dates/setup used, hypothesis, approved scope, implemented
versus activated changes, checks, observed outcomes, limitations and next step.
Give every finding a stable ID and keep deferred work visible. Do not mark the
whole goal achieved simply because one round ends, and do not run continuously
while Drew is using the bot: reviews happen when requested.

Fresh-session entry phrase: "Review our Discord harness improvement goals and the
latest round in .planning/2026-09-28-agent-os-reset, then evaluate what happened
since that round before recommending the next changes."
Opening this folder alone is not a verified automatic resumption mechanism;
the existing memory pointer helps discovery but is not a guarantee of recall.

Current round state: implementation started in an isolated worktree; no observation
window has started and the historical snapshots are not a complete baseline.

### First round ownership after the Jester coordination check

- Jester session 1553899450227757156 is active. Its EBI work copy differs in
  cogs/claude_chat.py, cogs/task_loop.py, ext/api_server.py, voice_labels.py and
  related tests; leave these files and both voice projects to that session.
- This session owns lounge.py, cross_backend_handoff.py and their focused tests
  for the first isolated slice. No global instruction/config/skill changes while
  Jester is building. Folder discovery/routing changes are deferred until their
  interaction with Jester can be coordinated, not silently declared complete.
- [x] Compact repeated lounge guidance while keeping coordination/auth examples;
  add a size-regression check and remove the automatic-push instruction.
- [x] Repair the Codex response_item history reader with legacy compatibility,
  mirrored-message handling, context/tool exclusions and malformed-record tests.
- [x] Run full verification, review the exact diff and prepare Claude's review
  handoff with changed/unchanged/deferred scope and the live integration caveats.
- [ ] After Claude review passes, reconcile both sessions' work, recheck active
  jobs, then perform the approved coordinated restart/publication/tag workflow.

These two repairs are a first slice toward the goal, not the entire harness reset;
global configuration selection, project-list design, GLM migration and memory
choices remain open. Do not advertise all changes as finished before that review.

## Phase 2 — one decision at a time (pending)

- [x] Agree project-local versus shared memory scope (design only; nothing moved).
- [x] Decide default carryover policy: none; discuss individual exceptions, with original data untouched during planning.
- [ ] Choose one short common instruction set and identify necessary backend-specific exceptions.
- [ ] Review one component or inseparable dependency group at a time as keep, leave out, replace, or investigate; record the everyday consequence.
- [ ] Select any genuinely needed additions individually; ECC, Hindsight and review tools remain candidates, not defaults.
- [ ] Define a visible approved list: what each addition does, why it exists, where it loads, and how it can be disabled.
- [ ] Agree how new additions and automatic behavior changes require review, and when unused additions are reconsidered.

## Phase 3 — assemble the proposed reset (pending)

- [ ] Summarize the proposed minimum setup, omitted features, unknowns and resolved decisions in plain English.
- [ ] Plan recoverable migration and isolation so active sessions, project files and unrelated tools are protected.
- [ ] Turn each approved proposed change into a separate 15–30 minute implementation task with its own test and simple local try-out; do not start those tasks.
- [ ] Specify how shared behavior and model-switch continuity will be checked later, with any paid testing separately approved.
- [ ] Review the complete proposal with Drew; obtain a new explicit implementation decision before changing anything.

## How to try it

There is nothing new to run yet; Drew can check the proposal in chat:

1. Can you tell what the bot will still do for you?
2. Is anything you rely on missing or still unexplained?
3. Is it clear that nothing has been removed or switched over yet?

## Errors and open limitations

- Full inventory and keep/remove decisions are not complete.
- Explicit plan-directory lookup initially returned no directory because this plan was new; create only this task's notes and do not replace another task's active pointer.
- An initial coordination script assumed an API secret was mandatory and skipped
  its request; source inspection showed local auth is optional, and ordinary
  localhost GET /api/sessions then succeeded without credentials. No auth bypass.
- A check for project-local .codex/config.toml returned missing; no such file was
  created and no shared/global configuration was changed.
- First-slice full verification exits 0 with 6,072 tests passed, but reported 20
  warnings plus a CollisionWatchCog mock task exception during teardown. Baseline
  attribution is unverified; preserve this caveat for review, not a clean-bill claim.

## Context

See `proposal.md` for motivation. This is one cross-boundary reliability change, not a
replacement agent framework. The existing SQLite repositories, lifecycle service, run helper,
provider handoff, worker ledger, and test suite already provide the necessary foundation.

### Initial evidence inventory

| ID | Priority / confidence | Evidence and remaining gap |
| --- | --- | --- |
| REL-01 | P0 / incorrect binding confirmed; first overwrite unknown | Service journal on September 28 records a Codex-to-Claude handoff at 18:54 and a new Claude ID; that transcript exists. Later replies fail because the session row pairs Claude with the old Codex ID. Trace identity writers; do not guess which first reverted it. `cogs/event_processor.py:415` and `:696` persist system and result IDs; `session_repo.py:132` accepts updates. |
| REL-02 | P1 / confirmed | `cogs/task_loop.py:1609` and `:2950` archive workers without closing their session records. Earlier inventory found 23 open Go Work records and eight occupied tags. After the user's later closures, the read-only 100-row snapshot still reports 23 open records, all in history state; this is not a full Discord-state audit of all 23. |
| REL-03 | P0 / restart defect confirmed | `cogs/task_loop.py:1143` resumes saved loops without checking explicit session closure. One closed build received later work after restart. Waiting checkpoints are also absent in the live version; saved loop records need migration-safe recovery. |
| REL-04 | P1 / verification weakness confirmed | Candidate branch `make verify` exited successfully with 6,145 passing tests and 19 warnings, but printed an unhandled CollisionWatch background-task exception. Existing `scripts/live-check.py:35` targets the older voice integration and later requires a tag for every open session. |
| REL-05 | P1 / observed observability gap | `ext/api_server.py:740` health lacks immutable running revision identity. File/commit timestamps alone do not prove which code a long-running process loaded. |
| REL-06 | P1 / known evidence gaps | Jester's September 28 handoff lists five unreviewed commits, no real microphone round trip, and one unexplained decrypt warning. None is proof of a specific new root cause. Local review/repair of both repos is approved; paid/live trials remain separately gated. |

The early review in `.planning/2026-09-28-agent-os-reset/round-2-early-review.md` also
documents excessive waiting polls, oversplit tasks, stall-message noise, and weak readiness
claims. Retain those as ranked follow-ups; do not silently fold a Go Work redesign into this fix.

Candidate work exists on `fix/harness-round-2-20260928`, with committed HEAD `17c65de`
plus uncommitted worker/tag/recovery changes and tests. It is not deployed. Preserve it,
review it against these contracts, and adopt only coherent, verified slices. The completed
checks above apply to that candidate state, not a future integration or the live process.

## Goals / Non-Goals

**Goals:** An evidence trail from incident to reproducer to fix; authoritative session identity;
recoverable cross-system closure; restart-safe waits; complete current-owner-V1 Jester
coverage; trustworthy diagnostics and release gates.

**Non-goals:** Blanket close-all cleanup, deleting transcripts/worktrees, speculative rewrites,
new global skills/hooks, autonomous repair loops, paid agent swarms, provider changes, or a
claim that every possible defect has been removed. No active user session is a test fixture.

## Decisions

### 1. Audit by claims and failure paths, then prioritize

Use the existing architecture and recent incidents to trace entry points, authoritative writes,
and restart behavior. For each finding record evidence, confidence, impact, reproduction,
expected result, affected files, candidate repair, and verification state. A suspicious pattern
is not a confirmed bug. Also record deliberate non-findings so intentional behavior is preserved.

Apply the useful methods researched through All Git without installing their bundles:

- [tech-debt-skill](https://github.com/ksimback/tech-debt-skill): architecture/churn orientation,
  file-cited findings, ranked repairs, and an explicit distinction between static audit and
  business-logic verification.
- [distributed-system-testing](https://github.com/shenli/distributed-system-testing): derive
  scenarios from product claims, prove injected failures actually occurred, and separate
  application, test-harness, and environment failures.
- [systematic debugging](https://github.com/obra/superpowers/tree/main/skills/systematic-debugging):
  reproduce, trace the cause, test the hypothesis, then repair and verify.

Existing TDD, test-guide, security-audit, and verify skills govern subsequent implementation.
Use current pytest/fakes/SQLite first. A new test dependency needs a concrete demonstrated
gap; no framework installation is part of this proposal.

### 2. Protect session identity at the write boundary

Inventory all repository/API/event/recovery/import writers and any relevant operational repair
scripts. Reconstruct REL-01's timeline using metadata and narrowly scoped logs; avoid copying
private prompt bodies into reports. The init and result paths both require investigation,
including error results that merely echo the requested ID and stale queued operations.

An accepted backend/ID pair is a unit of identity, separate from the selected backend setting.
Use the existing handoff to establish a replacement, then persist verified new identity.
Rejected resume IDs must not establish ownership. If interleaving writes reproduce the failure,
use a conditional update or generation guard at the shared write boundary; avoid introducing a
new identity store without evidence. Preserve legacy records with unknown backend compatibly
and label uncertainty rather than inventing provenance.

Recovery of the affected live binding is a separate targeted operation: validate transcript,
route, folder, and current idle state, preserve previous values, and obtain explicit approval.
Automatic fresh-start fallback could discard context or repeat work, so it is not the default.

### 3. Follow Discord's visibility: open means visible

Owner decision (September 29, `docs/usable-product-decisions-2026-09-29.md`): a session is open
exactly while its Discord thread is visible. `SessionLifecycleService` remains the single close
path; it already preserves history and models pending closure. `ThreadFollowCog`
(`cogs/thread_follow.py`) listens for Discord archive/delete events and sweeps every 5 minutes;
an archived or deleted thread (by hand, by EBI, or by Discord's 7-day auto-archive) stops any
running turn first, then closes with the `discord_archived` authority. That close posts, renames
and locks nothing and records a deterministic wrap-up without a model call. Un-archiving, or a
new typed or spoken user message, reopens the session with its stored native ID and backend;
nothing else (restart, reminder, report, follow-up, notification) posts into an archived
thread. Hand-made threads get a 7-day auto-archive window when EBI first sees them, so a quiet
week, not a quiet day, closes them. Following is on by default; `CCDB_FOLLOW_DISCORD_THREADS=false`
opts an instance out. An EBI-authorized close stays authoritative if Discord archival fails;
track enough pending work to retry archival without a paid summary/model turn.

For internal workers, persist explicit voice ineligibility at creation before the gateway event
or a list request can allocate a name. The owner's own threads get words first; workflow helper
threads use only leftover words and give theirs up when the owner opens a thread on a full pool. Share allocation synchronization in the process, retain
ordinary-session defaults, and release stale tags using complete relevant storage evidence,
not just the current API page. Verify process topology before assuming an in-process lock is
sufficient; do not add distributed locking for an unobserved deployment topology.

The existing parallel-task-loop spec prohibits deleting or locking completed worker threads;
review legacy paths as well as manifest workers. Do not preserve a legacy delete merely because
the first candidate patch retained it. Do not close blocked or unintegrated work as cleanup.

### 4. Restore durable waiting state without executing it

Add explicit saved wait/checkpoint data in the existing loop store and validate it on load.
Restore waiting-for-input and waiting-for-verdict before any call capable of model execution.
Honor explicit session closure before launch. Preserve active authorized recovery and existing
dispatch/integration idempotency; do not disable all recovery to stop one defect.

Legacy records without a checkpoint need deterministic reconciliation against session state,
plan, and build ledger. If the evidence cannot distinguish running from waiting, report a
recovery-needed state with zero model calls. Do not seed a guessed COMPLETE status or blindly
resume every legacy record. Never delete saved work to make the list look clean.

### 5. Verify the real contract with the current deployment configuration

Add or adapt a read-only diagnostic using existing repositories and genuinely read-only API
surfaces. The current session-list endpoint can allocate labels, so calling it is not a valid
proof that diagnostics do not mutate state. Compare storage before/after in tests. Report
coverage, reachability, conflicts, eligibility, and unknown native-store evidence explicitly.

Expose immutable boot revision/start identity through an additive health field and compare with
disk identity separately. Configure optional voice probes without hardcoding this operator's
service names into reusable package defaults. Keep older supported integrations compatible.

Make unexpected asynchronous exceptions visible to pytest through a scoped loop exception
handler and correct warning policy, with teardown that drains owned tasks. Fix proven fixture
errors and application errors in their respective locations. Do not hide problems by blanket
warning filters. Full checks run in parallel; focused checks precede integration checks.

### 6. Check representative sequences, not only individual methods

| Sequence / injected fault | Evidence required |
| --- | --- |
| Backend A -> B -> next reply -> process reload | Correct B ID persisted and resumed; A transcript retained |
| Bad resume error / stale result after rebind | Error/stale ID cannot replace the authoritative pair |
| Close -> Discord failure -> restart -> retry | Closed record stays non-runnable; no model call; archive converges |
| Archive in Discord while a turn runs -> type again | Run stopped, closed with no post; typing reopens with same native ID/backend |
| Worker spawn concurrent with allocation | Worker never acquires tag; user mapping unchanged |
| Eligible completion -> DB/Discord failure -> retry | Work/result preserved; completion ledger truthful and idempotent |
| Waiting/closed/ambiguous loop -> repeated restart | Zero unintended model/worker calls |
| All tags used by legitimate users | Explicit exhaustion; no live-tag stealing |
| Snapshot excludes stale holder | Correct release/diagnosis despite page boundary |
| Test assertions pass but task crashes | Gate exits nonzero with attributable evidence |

Cover interrupted close, explicit reopen, provider switch while closed, cancellation, duplicate
delivery, and restart during existing work in the boundary sweep. Record newly discovered
issues rather than changing behavior based only on a conjectured hazard.

### 7. Account for the whole Jester owner V1

Use Jester's recent decisions in `HANDOFF.md`, `SCOPE-jester-owner-v1-before-trial.md`
and `REPLACES_OLD_VOICE.md` as product authority. Existing tests and old incident notes
are evidence to inspect, not proof that every named behavior currently works or fails.
Keep linked Jester fixes in its own isolated worktree; do not relocate personal voice
logic into the reusable relay. No global framework or new model is needed.

The coverage ledger must have one row per current requirement, with source, code path,
test/scenario, observed outcome, evidence level and residual gap. The grouped inventory
below is the checklist for constructing that ledger, not a declaration of test coverage.

| Area | Required sequences and failure cases |
| --- | --- |
| Presence | Owner arrival, intentional leave, no same-presence rejoin, reconnect, new-presence reset, absence without brain polling |
| Attention | Dormant speech transcribed without model/action; wake; natural follow-up; side conversation/dismissal; owner-selected 60-second maximum; mentions versus commands |
| Speech | End-of-turn pauses/corrections; playback and queued-audio interruption; actually played text; noisy false barge-in; serialized brain turns |
| Authority/routing | Discord speaker identity; guest control rejection; faithful one-time prompt; exact IDs behind names/pronouns; corrections; one clarification for consequential ambiguity |
| Session actions | Empty create or create-with-task; backend/model applied before first turn; project lookup/refusal; status/history; stop/close; existing-session failure |
| Receipts/retries | Created/accepted/queued/running/completed/failed/unknown distinguished; durable action identity; lost response, replay and restart without duplicate dispatch |
| Quiet/privacy | Just-listen bypasses brain and cancels actions/audio; actual self-mute; talk-again; recording pause captures nothing; guest pause/owner resume; mode reconnect behavior |
| Transcripts | Notice; all speakers and actually spoken replies; one editable attachment per presence; timestamps/end marker; retention; allwork format compatibility without changing that project |
| Requested watches | Fixed target IDs; grouped dependencies; once-only persisted delivery; restart and quiet-mode cancellation; no unsolicited routine announcements |
| Faults/resources | Brain/API/STT/TTS unavailable; transport/decrypt faults; bounded queues and memory cleanup; no paid fallback or sacrificing unrelated EBI work |
| Performance | End-of-speech, STT, first model token, first audio and interruption timings with denominators; repeated speech under load; real-room feel |

Label evidence as UNTESTED, FAIL, OFFLINE PASS, LIVE PASS, or explicitly DEFERRED.
Guest conversation/control/grants are deferred by the current product scope; guests'
recording privacy is not. A text simulation cannot qualify as microphone, decrypt,
actual mute or latency proof. Review existing human simulation feedback before trials.
Historical results remain marked historical until rerun against an exact candidate.

First review `5653e5e`, `e53aa95`, and `5f16221` in Jester, then run installed offline
Node/Python checks and simulated conversations. Do not run an install-capable wrapper
blindly or invoke a real brain from a test. Every reproduced repair needs red/green
evidence. Read-only downstream contract inspection is allowed; allwork edits are not.

## Risks / Trade-offs

- [The observed bad binding does not identify its first writer] -> Trace/reproduce before
  selecting a repair; do not claim the worker/tag patch fixes it.
- [Legacy wait state is incomplete] -> Prefer visible ambiguity over unrequested spending.
- [Database and Discord cannot share one atomic transaction] -> Persist/retry incomplete
  external effects; test every interruption boundary and duplicate operation.
- [Stricter gates expose unrelated pre-existing fixture failures] -> Classify and make narrow
  repairs; do not silently weaken tests or turn this into unlimited test cleanup.
- [Large audit becomes endless] -> Deliver 15-30-minute checked slices and prioritize the
  reproduced P0/P1 failures; maintain a residual-risk list for the rest.
- [Passing fakes overstates readiness] -> Report offline and live evidence separately; a real
  microphone trial is an explicit user-assisted follow-up, not simulated proof.

## Migration Plan

1. Obtain implementation approval, preserve candidate work, and work in an isolated branch.
2. Reproduce REL-01 and review existing candidate repairs; keep identity and lifecycle patches
   separately reviewable. Complete offline scenarios and the security/full verification gates.
3. Produce a deployment checklist plus a dry-run reconciliation manifest with explicit targets,
   old values, authority, worker evidence, and proposed changes. No live mutation at this stage.
4. Request a bounded deployment/repair approval. Recheck lounge, claims, active turns, loop
   state, and runtime dependencies immediately before the maintenance window.
5. Capture a protected recovery snapshot and verified prior release. Apply only approved idle
   repairs through supported lifecycle operations; use conflict checks and an audit record.
6. Deploy the verified integration with a legacy-loop recovery plan that cannot trigger paid
   work. Probe actual build identity and consistency, then inspect for unexpected launches.
7. If checks fail, stop further rollout and restore the verified release as appropriate.
   Revert only affected live fields whose values still match the repair; do not overwrite newer
   work by blindly restoring an entire database. Retain transcripts and worktrees throughout.
8. Report offline/live/unknown outcomes, then observe a bounded set of real sessions for
   recurrence, failed resumes, tag conflicts, unexpected launches, latency, and task success.
   Paid or microphone trials require their own explicit authorization/input.

## Open Questions

- Which specific writer first restored the old native ID in REL-01? This is the first bounded
  investigation task; it determines the minimal patch, not the continuity contract.
- Which of the currently stale worker records meet the existing workflow's integration and
  close-authority conditions? Resolve per record in the dry run, not by directory alone.
- Does the Jester decrypt warning recur under a real microphone trial? Until then, report it
  as unverified and do not redesign audio handling based on a single line.

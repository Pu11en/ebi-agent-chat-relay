## 1. Freeze evidence and select the first repair slice

- [x] 1.1 Confirm implementation approval and inventory main, the candidate worktree, runtime identity, lounge, claims, and active turns; verify the checkpoint records exact revisions and preserves every existing edit without restarting anything.
- [x] 1.2 Reconstruct REL-01 from the handoff, native transcript metadata, session-row evidence, and all identity writers; deliver a timestamped causal trace or an explicit unresolved interval, without copying private transcript bodies.
- [x] 1.3 Audit session/recovery boundaries, including API, scheduler, import, event/error, queue, close/reopen, and worker paths; verify each finding cites evidence, confidence, impact, and an existing or missing test, and keep unproven hazards separate from confirmed bugs.
- [x] 1.4 Review the candidate branch against the new contracts and the two EBI commits named in the handoff; deliver accept/revise/defer findings, specifically checking legacy worker deletion, legacy loop recovery, and scope unrelated to these repairs.
- [x] 1.5 Build Jester's per-requirement evidence ledger from current product decisions and the complete design inventory; verify every current owner-V1 requirement maps to source, implementation, exact test or explicit gap, and evidence level without inferring live coverage from fakes.
- [x] 1.6 Review Jester commits 5653e5e, e53aa95 and 5f16221 and existing simulation feedback; deliver ranked file-cited findings, distinguish old incidents from current defects, and establish an installed-dependencies-only offline baseline without paid calls.

## 2. Repair provider-bound conversation continuity

- [x] 2.1 Reproduce REL-01 or its verified causal mechanism with fake backend events and a temporary real SQLite repository; verify a regression fails before the repair and captures the incorrect backend/ID pair without any model invocation.
- [x] 2.2 Make the smallest shared-boundary repair justified by the trace; verify cross-backend handoff, next reply, and reconstructed-process resume preserve the new binding and source history in the focused backend/session tests.
- [x] 2.3 Cover rejected-ID error echoes, stale results, queued replies across a switch, and legacy unknown-backend records; verify invalid/stale events cannot corrupt a valid binding and compatible legacy behavior remains intact.

## 3. Repair lifecycle and spoken-tag consistency

- [x] 3.1 Reproduce and repair eligible worker completion through the shared lifecycle, including manifest and legacy paths; verify temporary-DB tests prove logical closure, tag release, retained history, and no deletion or locking of completed worker threads.
- [x] 3.2 Add explicit internal-worker/reviewer voice ineligibility before allocation can observe creation; verify spawn/list/event interleavings and legitimate pool exhaustion preserve all existing user tag assignments.
- [x] 3.3 Make tag release independent of a limited recent-session page; verify closed holders outside that page release correctly. (Superseded 2026-09-29: "archived-but-open sessions remain unchanged" no longer holds; see 3.5.)
- [x] 3.4 Exercise close while active, Discord archive failure, retry after restart, and explicit reopen; verify no new turn enters a closing/closed session, existing turns follow the close contract, and reconciliation converges without a model call.
- [x] 3.5 Follow Discord (owner rule, 2026-09-29): an archived or deleted thread closes its session with the `discord_archived` authority and releases its tag; un-archiving it or a new message reopens it with its memory; the owner's threads get tags before helper threads. Done in `fix/usable-product-20260929` (ThreadFollowCog, reopen-first, restart guards); proven live with `scripts/discord-thread-proof.py` (all four stages PASS).

## 4. Repair restart recovery without losing authorized work

- [x] 4.1 Persist and validate waiting-for-input/verdict checkpoints; verify repeated stop/reload cycles restore the wait with zero backend/worker calls until authorized continuation.
- [x] 4.2 Honor explicit closure before loop launch and preserve work/history; verify a saved loop for a closed session cannot launch work or post reactivating messages after restart.
- [x] 4.3 Reconcile legacy or invalid checkpoint records against existing session/plan/ledger evidence; verify ambiguous cases remain visibly paused without spending, while fully evidenced authorized active work still recovers idempotently.

## 5. Make diagnostics and verification trustworthy

- [x] 5.1 Add or adapt a genuinely read-only consistency diagnostic with full relevant enumeration or explicit coverage limits; verify before/after storage comparisons, unavailable-source reporting, and fake runners proving zero model invocations.
- [x] 5.2 Expose additive immutable boot identity and start time separately from disk revision; verify a post-start checkout change cannot change reported running identity and unavailable Git metadata is labeled unknown.
- [x] 5.3 Align live-check configuration with supported deployment profiles and worker tag eligibility; verify offline fixtures cover Jester, the older optional integration, no voice integration, and legitimately untagged internal workers without hardcoded personal defaults.
- [x] 5.4 Make unexpected background-task exceptions and relevant coroutine warnings fail verification, then fix attributable fixture/application faults; verify a deliberately crashing background-task fixture exits nonzero and no blanket warning suppression hides failures.

## 6. Review the integrated release candidate

- [x] 6.0 Repair reproduced current-owner-V1 Jester defects from the review in its own worktree; verify red/green regressions, existing Node/Python suites and simulated conversations, recording separately any microphone/transport/performance evidence that still needs a live trial.
- [x] 6.1 Run the cross-boundary scenario matrix in design.md against the combined candidate, including repeated recovery and partial failures; deliver per-scenario command, actual result, injected-fault evidence, and remaining coverage gaps.
- [x] 6.2 Perform an adversarial review pass and the required security-audit skill, then run `make verify` in parallel-test mode; verify reviewed findings are resolved or explicitly deferred and the successful gate includes no unexplained asynchronous failures.
- [x] 6.3 Produce small local commits only after required checks, recording exact checked revisions; verify the integration excludes unrelated work and remains unpushed/undeployed pending separate approval.
- [x] 6.4 Prepare a dry-run reconciliation manifest and deployment/rollback checklist; verify each proposed record change has target identity, prior values, current idle state, completion/authority evidence, and exclusions for ambiguous records.

## 7. Separately authorized activation and outcome review

- [x] 7.1 Obtain bounded approval for deployment and the exact live repair manifest, then recheck live activity and recovery hazards; verify no restart or live write occurs before approval and no newly active work is interrupted.
- [ ] 7.2 Apply approved recoverable repairs and deploy the checked integration in the agreed idle window; verify health reports the intended revision, session/tag/loop state converges, history remains available, and startup launches no unintended paid work.
- [ ] 7.3 Run only explicitly authorized disposable live checks and arrange the user-assisted microphone trial separately; verify results distinguish offline, live, failed, and unverified paths without silently authorizing paid model calls or expanding Jester beyond current owner V1.
- [ ] 7.4 Review a bounded post-activation session sample against the frozen baseline; report task success, resume failures, state disagreements, tag conflicts, unintended launches, and latency with denominators, plus a ranked residual-issue list rather than a blanket bug-free claim.

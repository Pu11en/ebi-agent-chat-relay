# Harness improvement Round 2 — early session review

## Verdict

Round 1 improved organization and preserved useful work, but the first six hours
show that the largest remaining cost is the execution loop, not the optional skill
catalog. Long sessions repeatedly resend large histories for every tool result,
workers poll commands too often, and Discord posts noisy false-stall messages.
The next round should fix deterministic lifecycle and observability behavior before
adding memory, skills, evaluators, or another agent framework.

This is an early sample, not the planned several-day comparison. It is useful for
high-confidence defects and workflow waste, but it cannot establish long-term
quality, savings, or Claude/Codex/GLM parity.

## Frozen observation window and setup

- Window: 2026-09-28 12:46–18:51 CDT, beginning with the v4.2.0 activation.
- Release baseline: v4.2.0 / `4e0178e`; queue fix `1514f26` was also active.
- Runtime restarted at 17:58 from `726ecaf`, so explicit empty-thread creation was
  active. The later voice-tag fix `48f67d5` was committed at 18:16 and was not in
  the running process during this review.
- Current `HEAD` was two commits ahead of GitHub main. It was not release-clean:
  the focused API/session suite had 3 failures and ruff found 2 overlong lines.
- Recent work used Codex almost exclusively. One Codex-to-Claude switch began at
  the end of the window; there is no completed Claude or GLM comparison sample.

## Coverage

- 12 Discord session rows used during the window: two ordinary long-running
  project threads, one Jester control thread, and nine Go Work task/review threads.
- 20 Codex rollout files containing 74 started turns, 60 completed turns, four
  recorded aborts, 1,273 custom tool calls, and 1,456 model steps.
- 658 most-recent Discord messages sampled across those threads. The API caps each
  thread at 100, so the two longest threads are tail samples, not complete chats.
- Service journal, live health, session registry, lounge, claims, git/runtime
  identity, focused tests, and current source were inspected read-only.
- No paid evaluator, new agent, transcript export, service restart, or live action
  was used for this review.

## Measured execution data

Codex reported 170,951,047 input tokens, of which 167,552,256 were cached, plus
601,062 output tokens during the frozen window. These are processed-token counters,
not a bill or a claim of equivalent uncached cost. The uncached input difference was
3,398,791 tokens. The two long ordinary project sessions accounted for about 164
million processed tokens and 1,177 tool calls as their histories grew.

The average was 17.2 custom tool calls and 19.7 model steps per started turn. One
three-minute read-only review processed about 710,000 tokens across 18 tool calls;
nine calls were one-second polls of running pytest processes. It reached the right
review verdict, but the wait loop repeatedly invoked the model when no new decision
was possible.

The recent-message sample contained 34 separate hard-stall posts, including 22 in
the Jester thread's last 100 messages. The status manager deliberately rearms its
callback after every tool event, so one healthy long turn can post many warnings.
There were also 89 Discord 429 warnings after the 17:58 restart while the bot added
members to old threads; they ended after startup. Shutdown emitted the known
aiosqlite event-loop-closed traceback.

## What improved

- All sampled session rows had a specific project or managed Go Work directory;
  no new project output was observed in the loose `main-projects` root.
- The audit session produced checked, source-backed work and verified live deploys.
  It corrected unsupported claims when deeper evidence contradicted the first pass.
- Go Work workers generally stayed within their assigned files, ran checks, made
  small commits, and gave explicit completion evidence. Review workers caught and
  disclosed an environment-dependent full-suite failure rather than hiding it.
- Queued-reply behavior has focused passing tests, and no same-thread process
  overlap appeared in the reviewed runtime evidence.
- Cross-backend handoff reached Claude with the bounded transcript path at the end
  of the window. Its outcome is still in progress, so continuity quality is unknown.

## Findings

### R2-W01 — excessive model loops while waiting

High confidence. Workers used one-second `write_stdin` polls while tests ran, and
each poll caused another model step with the full current context. A simple review
used nine such polls. Prefer a deterministic wait of 10–30 seconds for tests and
builds, with no model invocation until output or completion is available. Check:
replay one representative focused/full test task and compare model-step count,
elapsed time, outcome, and reported token counters.

### R2-W02 — oversplit Go Work tasks and repeated verification

High confidence for the sampled plan, not every Go Work run. Multiple workers and
reviewers revisited adjacent parts of the same snapshot assertion, and several ran
the 6,000-test suite despite a narrow one-line/test-only outcome. The work was
careful, but bundling the inseparable assertion change and running one independent
review would preserve quality with fewer sessions. Keep this as a Go Work follow-up;
the earlier reset boundary says not to redesign that subsystem in this round.

### R2-U01 — false-stall Discord spam

Confirmed in code and messages. A hard-stall callback is once per inactivity period,
then tool activity rearms it, producing repeated new chat posts. Keep reaction state
updates, but post at most one textual warning per turn, preferably by editing the
existing status message. Check: several artificial think/tool/stall cycles in one
turn produce one warning, while a new turn can warn once again.

### R2-C01 — restart recovery asks for approval again

Confirmed in source and six observed injected prompts. The generic recovery prompt
tells the agent that approval may be lost and requires user reconfirmation before
code, commits, or PRs. This conflicts with the shared rule that authorization and
preferences persist, and it caused sessions to pause until Drew said yes/continue.
Recovery should report the interrupted state, reload the saved conversation, and
continue within existing authority; it should ask only when required context is
actually absent. Check: an interrupted authorized local task resumes without a new
question, while a genuinely missing destructive-action decision still pauses.

### R2-Q01 — capability claims outran evidence

High confidence from the Jester session. The agent initially said Jester could
check/control sessions and report progress after offline checks. The live trial then
showed that natural Zoro/Jobs requests did not reach EBI, with no task/session POST.
The later simulation and evidence labels were much better. Every capability report
should carry a deterministic state: implemented, simulated, live-verified, or
failed, and user-facing readiness must use the weakest required state. Check: a
feature with passing mocks but no live evidence cannot be presented as ready.

### R2-L01 — localhost handoff was not durable

Confirmed by the session. The review page was reported running, then refused the
user's connection because its process ended with the agent turn. The repair used a
persistent user service and verified Windows and Linux access. Check: every handed-
off localhost URL survives the creating turn and is probed from the user's access
side before it is described as ready.

### R2-I01 — active workers retained stale project instructions

Confirmed, with an important attribution limit. Go Work copies created before the
release still contained the old 5,301-word AGENTS instruction envelope rather than
main's current roughly 1,000-word combined global/project rule set. Normal git
worktrees retain their branch contents; Round 1 did not and should not silently
rewrite ongoing branches. This means those worker results cannot measure the new
project-instruction footprint. Future reviews must record the effective instruction
hash/size per rollout and separate pre-activation worktrees from new ones.

### R2-D01 — runtime identity remains too weak

Confirmed. `/api/health` reports liveness and notification backlog but no release,
commit, or start time. The latest source fix was therefore newer than the running
process with no health-field evidence of drift. Add immutable boot identity to
health/status and compare it with disk HEAD without implying that every dirty file
belongs in a deployment. Check: after a new commit without restart, status names
the running commit and on-disk commit separately.

### R2-V01 — current voice-tag fix is not ready to deploy

Confirmed. The running process predates `48f67d5`. Current source fixes the live
tag-stealing cause, but three API tests fail because one existing fixture lacks an
async `thread.edit`, and ruff reports two long lines in the empty-thread validation.
Fix and run the required verification before the next coordinated restart; do not
restart solely to pick up the commit in its current state.

### R2-S01 — archived Go Work sessions remain logically open

Confirmed after the initial review from both control-plane data and Discord's
channel API. EBI reports 17 lifecycle-open session rows. Exactly 15 of them use
Go Work directories and Discord reports all 15 worker threads as archived; the
other two are the non-archived Jester and Audit conversations. Eight of the ten
spoken tags are held by those archived workers, exhausting the pool for new
user-addressable conversations.

The source cause is direct lifecycle bypass, not a Discord sidebar discrepancy.
Task-loop completion calls `thread.edit(archived=True)` but does not close the
corresponding session record. `VoiceTagger` correctly releases only records whose
lifecycle is closed, so it has no truthful signal that these workers are finished.
The same direct-archive pattern also exists for other ephemeral worker paths and
should be audited with the same rule.

The permanent repair needs both halves: terminal workers must close their session
record when they archive, and ephemeral workers/reviewers need an explicit
non-addressable session kind so they never consume a spoken tag while running.
Do not infer this from a title prefix or folder name. After that behavior is tested
and active, perform one bounded reconciliation of the 15 confirmed archived Go
Work rows; do not blindly close every idle/history session.

## Method borrowed from proven repositories

- OpenAI's eval guidance: define expected behavior, run representative inputs,
  analyze results, then iterate. This review uses actual work plus successful and
  failed cases, not only synthetic prompts.
- SWE-agent trajectories: retain the exact query/config and each action,
  observation, and environment state; inspect trajectories separately from the
  eventual benchmark verdict. Codex rollout files already contain most of this.
- Inspect AI logs: record run status, configuration, sample outcomes, errors and
  token usage; inspect individual samples and aggregate only comparable groups.
  Its repeated-message deduplication also reinforces fixing context growth at the
  harness/log layer rather than adding prompt advice.
- Alibaba OpenCodeReview: enforce precise selection, grouping and validation in
  deterministic code, then give the model a narrow judgment task. Its production
  trace analysis explicitly examines tool frequency and repetition, which maps to
  the polling and oversplitting found here.

The recommendation is to reuse these principles with existing ccdb/Codex records.
Do not install their platforms or add another paid evaluator for Round 2.

## Recommended Round 2 slice

1. Make session review repeatable with a small read-only local summarizer over the
   existing database, Discord API, journal, and Codex rollout metadata. Record the
   window and denominators; never copy transcript bodies into reports by default.
2. Fix once-per-turn stall messaging and restart recovery semantics with tests.
3. Finish the existing empty-thread/voice-tag changes to clean verification, then
   deploy them only after the active Jester claim and audit turn are clear.
4. Add running versus on-disk build identity to health/status.
5. Route R2-W01/W02 into the separate Go Work improvement plan: longer automatic
   waits, related-task bundling, and one verification owner per artifact.

Activation should begin a new observation window. Compare a bounded mix of simple,
long, worker, resumed, and switched-model turns. Claude and GLM remain explicitly
unknown until completed samples exist.

## Implementation checkpoint

The first high-confidence slice is implemented on isolated branch
`fix/harness-round-2-20260928` at commit `17c65de`:

- a turn can emit at most one textual hard-stall warning, while tool activity still
  resets its reaction timer;
- shutdown, upgrade, and fallback resume prompts continue work authorized in the
  saved conversation instead of asking for blanket re-confirmation;
- the existing voice-tag fixture and formatting failures in R2-V01 are repaired.

TDD evidence: the five changed behavior tests failed against the old code, then
passed after implementation. `make verify` passed formatting, lint, Pyright, and
6,137 tests; the public import check also passed. The optional broad Ruff security
scan still reports 57 pre-existing baseline findings and no finding introduced by
this diff. The commit remains isolated and the service was not restarted because
the active Jester session still owns the overlapping EBI voice-tag work.

R2-S01 supersedes voice-tag cleanup as the next priority: fixing tag allocation
without fixing worker lifecycle would only hide incorrect open-session counts,
while closing workers without classifying them would still let short-lived workers
take and rename tags during execution.

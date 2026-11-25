# Usable-product build — Drew's decisions (2026-09-29, grilling session, cut off by usage limit)

Source handoff: handoffs/2026-09-29-usable-product-handoff.md. Plan: docs/usable-product-plan-2026-09-29.md
(branch fix/harness-round-2-20260928). Read-only code map from 9 reader agents: scout-map.json (same folder;
`maps[]` per area, `critique` has planCorrections, ranked ownerQuestions, assumedDefaults, missingWork, buildOrder).

## Decided by Drew
1. Build order: BOTH at once (EBI + Jester side by side). Turn Jester on first (no EBI restart), EBI right after.
2. Quiet threads: Discord auto-archive after 7 quiet days = closed session. A message wakes it with its memory.
3. Archive while the AI is working: STOP the work at once. Typing in the thread later picks it back up.
4. Audio: Drew uses headphones/headset (no speaker echo). Cut-outs are noise / STT guessing, not echo.
5. Brain until Oct 4: ADD CLAUDE AS BACKUP BRAIN (Codex first, Claude when Codex is out; uses his Claude plan).
6. Name tags: DREW'S THREADS FIRST. Helpers get leftovers; a helper gives up the last tag when Drew makes a thread.

## Defaults taken because Drew's answer showed the question was unclear (he may change them)
7. Interrupting: "pause, then decide". Drew's sound -> Jester pauses; cough/"mm-hmm" -> carries on where it left off;
   real words -> stops and listens; "stop" always stops. Jester itself NEVER says "mm-hmm" (Drew's firm ask).
8. Confirming: do it, then tell me (no "are you sure"). Everything recoverable: a closed thread comes back when
   Drew types in it (needs explaining to Drew: archived threads are hidden, not deleted; Discord shows them again
   on a new message, and after this build EBI reopens the session too).

## Round 3 (answered)
9. Old build thread "🔁 Task loop · jester-voice": Drew hates the "looks good" wait, BUT when asked about an
   "automatic good" redesign he said Go Work is a whole other can of worms, he is scared of side effects, and
   "don't mess with anything that big". DECISION: DO NOT change the Go Work flow in this build. Only three
   protective fixes: (a) never post into archived threads (guard), (b) the finished build thread is closed
   properly (workflow authority) instead of archived-without-close (the ghost maker), (c) on restart, a build
   whose thread is archived/missing is dropped silently. The revived thread itself: archive it by hand; its branch
   (gowork/plan-jester-drew-voice-slice-20260928-095922, 55 commits behind, work redone on main) stays; merge nothing.
   A separate, later conversation is needed for any Go Work flow change (auto-keep, auto-fix, undo).
10. Voice search of closed threads: LATER. Only open threads for now.
11. Scratch test thread in his Discord ("scratch archive check"): YES, delete it after.
12. Live voice test: ping him ONCE at the end, after both bots are updated.
13. GitHub: no push unless Drew says so (standing rule).

## Interrupt rule as built (refined from the critic's analysis)
- speech_start only after ~288 ms of voice and it no longer stops playback; the recognised text at the
  pause/turn_end event decides: backchannel-only -> ignored (no stop, no turn, no transcript line);
  stop phrases ("Jester, stop", "stop", "shut up", "hold on") -> stop at once; real words -> stop + new turn;
  sustained voice ~1 s -> stop. No pause/duck on every hum (would stutter). Jester never says filler.

## Build state
- EBI worktree: ~/.local/state/ccdb/session-wt/usable-product-20260929 (branch fix/usable-product-20260929 from main 307d15c)
- Jester worktree: ~/.local/state/ccdb/session-wt/jester-usable-product-20260929 (branch fix/usable-product-20260929 from main 1348470)
- Workflows: EBI wf_ab3808a8-e8c, Jester wf_25fd14b9-479 (scripts under ~/.claude/projects/.../workflows/scripts/)
- Activation after both gates are green: Jester first (ff merge + restart), then EBI per the corrected checklist.

## Notes from the scout map worth reading first
- Today's owner wording is in the room transcript, NOT logs/turns.jsonl (that holds Jester's own speech).
- status-one/session-discuss answers are handed to Luna, so they fail while Codex is out; model-free answers must
  bypass the Luna hand-off (jester src/conversation.mjs ~357).
- podlox already got tag [zoro] after a GET /api/sessions at 10:02 CDT (side-effecting GET) — evidence is stale.
- Jester acts after an 800 ms settle with no confirmation and no undo today.

## Model switch (14:50 CDT)
- Drew switched the session to Opus 5.5 and asked to "just use opus 5.5". Both workflows were stopped right after
  all Group A steps finished (only the two Gate A checkers were in flight; no commits yet) and resumed: Group A
  step results reused from cache; every later agent runs with model 'opus' (verified claude-opus-5-5).
- Commit attribution from here: "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>".
- Safety copies of the uncommitted Group A work at the moment of the switch: session scratchpad
  (ebi-groupA-uncommitted.patch, jester-groupA-uncommitted.patch).
- Current task IDs: EBI wssr86a1a (run wf_ab3808a8-e8c), Jester wz2gade1b (run wf_25fd14b9-479).

## Fastest path (15:05 CDT) — Drew: "make sure we have the fastest path. no security no safety"
- Dropped: security-audit passes, the per-group checkpoints (gates), extra reviews. Builders run at effort
  "high" on Opus 5.5. Remaining work merged into 8 parallel steps: EBI E1 thread-follow cog + tag priority,
  E2 chat cog (reopen on message, stop/mute, restart guards, 7-day window, sweep first), E3 surface mute,
  E4 other posters + tag_words, E5 contract docs; Jester J1 conversation, J2 brain wiring + latency, J3 sim + docs.
- Kept (seconds each, needed to deploy correctly): one full `make verify` at the end; a 1-second backup; an
  idle check so a restart can't kill a running job; the import gate (a failed import makes pre-start roll back
  to a stale Sept-10 checkpoint).
- Runs: EBI part 1 w5uq0wi0i (wf_ab3808a8-e8c: cached A1-A4, then E1+E2), EBI part 2 w7o5vx0m2
  (wf_bdf80dc7-196: E3, E4, E5), Jester wehrrayqf (wf_25fd14b9-479: cached A5-A9, J1-J3, final gate).
  EBI final gate script: ebi-final-gate.js (launch with args {reports:[...]} after both EBI parts finish).
- Snag handled: openspec/changes/stabilize-session-reliability/ is untracked in the live checkout only; the
  final gate keeps it out of the branch (moves any worktree copy to the scratchpad) so the merge can't clash.
  Apply the rule flip to the untracked originals in place after activation (non-destructive note/edits).
- Switch-on scripts (this folder): activate-jester.sh, activate-ebi.sh (idle check, before/after Discord
  state of every open row, archives the revived Task loop thread 1554145503506333736 per Drew, backup, merge,
  import gate, start, health, sweep result, "posted into archived threads" check), discord-threads.py.
  Then: CCDB_PROOF_CONFIRM=yes .venv/bin/python scripts/discord-thread-proof.py and the live check.

## Jester live (15:30 CDT)
- Jester build: 9 commits on fix/usable-product-20260929 (9807770..4e218a0), fast-forwarded into jester-voice
  main and restarted with activate-jester.sh; "[jester] ready" at 15:30:33. Backup under
  ~/.local/state/ccdb/activation-backup-<stamp>/jester. Checks: npm test 257/257 (x6), sim 19/19, worker 18.
- Claude brain latency (1 cold turn each): default 3.5 s to first sentence; with MAX_THINKING_TOKENS=0 2.1 s.
- Follow-up running (wddqkw6go): intent proposer through the same Codex-then-Claude fallback (Drew's brain choice
  covers it). Needs one more Jester restart when done.
- Not run: real-model worker tests (GPU busy with the live worker). Owner knobs left as specced: "stop it",
  "hold up", "hush" are not stop phrases; a bare "No." counts as real words.

## EBI live (15:34 CDT) and proof
- Final gate: make verify EXIT=0 (6383 passed, pyright 0, lint clean), 10 commits (7410812..35c4721).
  activate-ebi.sh merged it as b7a5753 and restarted; backup ~/.local/state/ccdb/activation-backup-20260929-153356.
- Results: EBI open rows 24 -> 1 (podlox [zoro]); zero archived threads were posted into by the restart; the
  revived "Task loop · jester-voice" thread archived per Drew (its work stays on branch
  gowork/plan-jester-drew-voice-slice-20260928-095922; nothing merged).
- scripts/discord-thread-proof.py on the live bot: spawned open+tag luffy / archived closed+released /
  unarchived open+luffy / deleted closed — all PASS.
- Found: Discord shows 5 active threads Drew is a member of; 4 belong to OTHER bots (david: cranesignal,
  youtube-money; "I mac codex": meme-explorer, old ebi-agent-chat-relay thread). EBI = bot "drewai". Fix in
  progress (wdcwe625e): snapshot counts only EBI's own threads and lists other_threads; Jester mentions them.
- Planning files (untracked originals) updated in place with the owner rule; originals backed up under
  activation-backup-20260929-153356/openspec-originals; tasks.md 3.3 marked superseded, 3.5 added.
- Jester also live on 1fb3ba9 (intent proposer through the Codex-then-Claude fallback; real Haiku reply parsed).

## Final live state (15:55 CDT) — waiting only on Drew's voice check
- EBI main b5825ba (merges of fix/usable-product-20260929 incl. f2cc820 other_threads + 1ab23c6 owner names).
  Live check (jester profile): 15 PASS, 0 FAIL, 1 SKIP (needs a real voice turn with ownerText).
  open_count 1 == discord_active_threads 1; other_threads lists david's and I mac codex's 4 threads.
- Jester main 9a53c04 (session names spoken without "[tag] 📂"; proposer via Codex-then-Claude).
- Dry run of Jester's model-free answers on live data: correct for what's open / do you see podlox /
  pod locks / youtube money / why no tag / find meme explorer (scratchpad dry-run.mjs, read-only).
- Nothing pushed. Both mains are ahead of origin. Rollback: backups under
  ~/.local/state/ccdb/activation-backup-20260929-153356 (first EBI switch) and -154437 / later ones;
  EBI code-only rollback breaks session reads (see docs/activation-checklist-2026-09-29.md).
- Open items after the voice check: owner knobs ("stop it"/"hold up"/"hush" not stop phrases; bare "No."
  counts as words); real-model worker tests not run (GPU busy); no security audit (Drew's call) — the
  project rule asks for one before any push/release; Go Work flow unchanged (Drew: separate conversation).

## 17:01 CDT — quick fixes after Drew's speaker test (Jester 0870dad, live)
- Test was on speakers: echo made Jester cut itself off (Drew confirmed). Fixed: "uh" before commands; unknown names answer with what is open; "busy" collision retries instead of "Luna is out"; full reply text in transcript. npm 267/267, sim 19/19.
- Next: Drew retests with headphones (script in chat). Not built: practice folder for create tests; "ask Zoro directly" idea (Drew undecided).

## 17:15 CDT — pushed for a helper (Drew asked)
- jester-voice main pushed to GitHub (public): 94030c0, incl. STATUS-2026-09-29.md start-here page.
- EBI main is branch-protected: pushed as branch live-2026-09-29 and opened DRAFT PR #35 (https://github.com/Pu11en/ebi-agent-chat-relay/pull/35). Draft => the owner auto-approve/auto-merge workflow does not run. Secret scan of both unpushed ranges: 0 hits.

## 17:35 CDT — Jester 6e777a8 live and pushed
- Drew: "delete the Luffy session" did nothing (delete not a command; chat said "I will check"). "please make a thread inside of the jobs folder" was sent as a TASK, so the jobs agent created /home/drewp/main-projects/jobs/thread (stray; left in place, ask Drew).
- Fixed: delete/remove/kill/get rid of = close; bare "make/open a thread in X" = empty session; "open a session in X" keeps the what-should-it-work-on question, "nothing yet" = empty; chat never promises to check and tells the exact command. npm 271/271, sim 19/19.
- Echo again in this session (lines "Keep verified to its first task data", "I will check whether the lucky session exists" were Jester's own voice).

# Handoff — voice control and reliability in ccdb (2026-09-27)

Thread tag: `zoro` · repo: `/home/drewp/main-projects/ebi-agent-chat-relay`
Drew's user id: `488763953397235712` · continues
`handoffs/2026-09-26-bravo-ebi-agent-chat-relay.md` (read that for the original
voice-control build; this file supersedes its "next steps").

## Goal — what we are ultimately trying to achieve

Drew runs his coding agents **by talking**, not typing. He sits in a Discord voice
room and speaks; sessions get created, steered, reconfigured and closed from his
voice alone. He reads the replies as text — **he has explicitly and repeatedly
ruled out spoken output (TTS). Never build it.**

The deeper goal he named on 2026-09-27, and the one to optimise for: *"How do I not
be doing this forever?"* Every bug on 2026-09-26 was found by **him hitting it**
while 6,000+ unit tests stayed green. He is currently the smoke detector. The work
is to replace him with something that notices first. `make live-check` is the first
instalment of that.

The standing instruction over all of it: **delete, don't add.** He asked twice for
things to be simpler, and every accepted change this session removed code.

## Where things stand — what is done, what is in progress, what is broken

**Everything below is live and verified.** `make live-check` reports **16/16** —
the first clean run. Both services (`ebi-agent-chat-relay.service`,
`drew-ai-voice-transcripts.service`) are `active`. 26 commits sit on local `main`,
**unpushed** — `main` is protected, so a follow-up PR needs a branch.

### Voice, as it now behaves

**One rule: say a name, talk, go quiet for ten seconds.** A tag locks a target;
everything said afterwards accumulates; any pause under 10s resets the clock; ten
seconds of silence sends the lot as **one message**. The aim is then released — the
next run needs its own tag, and **with no tag nothing is sent at all.**

That last part is load-bearing, not an oversight. The recogniser drops words: on
2026-09-27 "Luffy" never reached the transcript, and under the old 90-second
keep-listening window every sentence after it flowed silently into the previous
thread (`nami` swallowed everything, `luffy` got nothing). With an unreliable
recogniser, *"nothing happened"* is information he can act on and *"it went
somewhere you did not choose"* is not. **Silence is the designed failure mode.**

Other current behaviour:

- A later tag **inside** a run is just a word. The first tag owns the run, so
  naming another thread mid-sentence cannot redirect what is being said.
- Silence is measured from when he **stopped speaking** (`captured_at +
  duration_ms`), never from when the text arrived — transcription lags up to 30s
  here and timing off arrival would count that lag as a pause.
- Recogniser noise ("Thank you.", "Okay.") is dropped and does **not** reset the
  clock; counting it as speech would hold a run open forever.
- **No cancel.** "Stop listening" was deleted.
- **One line per run** in the transcript channel: posts "Listening for X" when the
  tag lands, then rewrites *that same line* into what was sent.
- **Ten tags**, not 26: `luffy zoro nami sanji chopper franky jinbe usopp shanks
  mihawk`. Each answers to its known mishearings ("Zorro" → `zoro`, "Lucy" →
  `luffy`). Currently assigned: `zoro` = this repo's thread, `luffy` = politics
  thread, `nami` = the aldus.
- **A spoken instruction carries the same authority as a typed one**, including
  push/deploy/publish/release. Drew removed the old restriction himself.
- Three things need no tag: *"make a new session in the aldus folder and …"*,
  *"close everything I'm not using"* (max 25 per sweep, paced), and *"what model
  are you on?"* / *"switch to opus"* / *"use codex"* (immediate, does not wake the
  session).
- Only the owner is obeyed. Speech recognition is fully local (`small.en`).

### Fixed this session, beyond voice

- **Discord rate-limit storm.** 6,012 `429`s, up to 120/minute. Edits were paced
  per message (stream 1.5s, each tool timer 5s) while Discord meters **per
  channel** — 15 messages in one thread ≈ 3.7x over, each rejection costing ~0.9s
  of backoff. Now one shared budget per thread
  (`claude_discord/discord_ui/edit_budget.py`), using the pacer moved from
  `claude_teams/` to `claude_code_core/pacer.py`. Tool counters also wait 10s
  before appearing — they were most of the load and say nothing about a fast call.
- **Closed sessions** no longer appear in Sessions and no longer hold tags (25 of
  26 were held by dead conversations).
- **Every thread is tagged at creation**, via `on_thread_create`, guarded on the
  **category boundary** rather than a channel list. Tagging previously happened
  only inside `GET /api/sessions` and `POST /api/spawn`, so it depended on the
  voice companion polling.
- **Context cleanup** hands the spoken tag to the continuation thread and closes
  the old session itself.
- **Stale tags leave titles.** `DiscordThreadSurface.archive` strips the tag
  *before* archiving, because Discord refuses to rename an archived thread.
- **The Todoist watchdog self-disables** when its script is absent (was 467
  identical errors in a day).
- **`make live-check`** — 16 checks against the *running* system.
- **The 38-command slash surface is cut to ~17** via
  `CCDB_RETIRE_SUPERSEDED_COMMANDS=1` + `CCDB_RETIREMENT_KEEP` in `.env`.

### Known broken / open

1. **Retirement ordering bug (the immediate next task).** `retire_superseded_commands`
   runs inside `setup_bridge` (`claude_discord/setup.py:829`) but custom cogs load
   afterwards in `claude_discord/main.py:218`. So a custom-cog command can **never**
   be retired regardless of the keep list — `/upgrade` survived for this reason. 21
   commands were retired; 23 were expected.
2. **`/upgrade` is misconfigured and would fail.** `examples/ebibot/cogs/auto_upgrade.py`
   defaults to `~/discord-bot` (does not exist) and `discord-bot.service` (does not
   exist; the real unit is the **user** unit `ebi-agent-chat-relay.service`), uses
   `sudo` (which needs a password here), and **passes no `drain_check`**. So the
   drain-aware safe-restart mechanism has never worked on this machine — which is
   *why* restarts feel dangerous and fixes pile up. **A user unit needs no sudo at
   all.**
3. **26 commits unpushed.** Nothing is on GitHub.
4. **Seven claims are still unproven** — see
   `.planning/2026-09-26-ccdb-issues/unproven.md`. The big one: `live-check` drives
   `parseByTag`, which is *one function in the middle* of the real path. Audio →
   whisper → transcript → controller → API → thread is not exercised end to end,
   because **there is no way to inject a transcript into the running voice
   companion**. Until there is, "voice works" can only be proven by Drew speaking.
5. **`tests/test_deploy_recovery.py::test_runtime_hook_loads_fallback_then_returns_to_main`**
   fails locally, passes in CI. Pre-existing, documented in CLAUDE.md. Ignore it.
6. ~119 MB of leftover `.worktrees` directories and 531+ warnings about them. Low
   priority; the warnings should report once per worktree instead of per turn.

## Decisions — what was decided and why (so it is not re-asked)

**On how to work with Drew**

- **One question per message, always lettered multiple choice**, recommendation
  first. He answers with a single letter, so a batched round is ambiguous. He said
  this explicitly; it overrides the `grilling` skill's own format. Saved as memory
  `one-question-at-a-time`.
- **Never ask him about internals.** He pushed back hard on a question about tool
  timers: *"no idea what u saying and why it pertains to me."* Routine engineering
  calls are yours to make.
- **Verify against the live system before saying "done".** He said: *"you might not
  be solving it, and you think you are, but you're not."* He was right three times
  in one session.
- Short replies. Cards only when he asks ("show me", "summary", "details").

**On voice design**

- **Silence is the failure mode**, not a fallback target. See above.
- **The first tag owns the run**; later tags are words. Switching mid-sentence is
  how his words reached the wrong thread.
- **Tags are compared exactly**, never fuzzily. The consonant skeleton of a
  four-letter name is two characters, so fuzzy matching would route `nami` and
  `kaido` to each other. Mishearings are a curated list shipped with the session as
  `voice_label_aliases`, grown from real transcripts.
- **The tag list is never fed to the recogniser as a hint.** It was, and the bias
  was strong enough that room tone came back *as* tag words ("yankee zulu", 12
  times) and "bravo" was **inserted into the front of a real sentence**. That is the
  root cause of the whole 2026-09-26 "voice is broken" day — and the fix existed in
  the repo, undeployed, for hours.
- **A tag pool word must not be an everyday English word.** `law`, `ace`, `brook`,
  `robin` and `smoker` are all One Piece characters and all disqualified: a tag
  occurring in ordinary speech addresses a thread by accident.
- **No two tags share their first two letters.** Enforced by a test.
- **Ten tags, accepting the ceiling.** Past ten live threads the rest go untagged
  and are unreachable by voice. Only affordable because closed sessions no longer
  hold tags.
- **Only one way to address a thread.** "Put this in the X thread, do Y" and its
  177-line name-guessing resolver were deleted (~500 lines with tests). Every
  thread has a tag; scoring could only add ways to be misunderstood.
- **A spoken instruction may push and deploy.** Drew's call. The old block made
  saying a thing count for *less* than typing it, and was enforced only by asking
  the model nicely in a prompt — so it constrained obedient sessions and nothing
  else. The mishearing risk is answered by the transcript channel showing the exact
  delivered text.

**On reliability**

- **Discord meters edits per channel, not per message.** One budget per thread.
- **A log line is not a report.** A failure repeating on a timer is the most
  ignorable kind; surface it once, with a count.
- **Unit tests could not have caught any of this session's bugs.** They live in the
  seams: deployed-vs-committed artefacts, a refactor dropping a field the *other*
  process reads, Discord's real limits, and accumulated live state. Add checks
  against the running system, not more mocks.
- **`open-code-review` (Alibaba, via `npx @alibaba-group/open-code-review`) earns
  its place.** `ocr delegate preview|rule` is free, takes ~1s, and needs no API key
  — it emits file selection plus a rule set that an agent then applies. Applying
  those rules to this session's own diff found **four real bugs** that 6,000+ green
  tests missed. `ocr review` (the part that finds bugs itself) **does** need a paid
  LLM key. Drew chose: paid key on pull requests only, key stored locally, never in
  GitHub secrets — **not yet set up.**

**Standing rules that did not change**

- **Bot restarts are Drew's call.** Announce in the AI Lounge first. Never
  auto-restart on idle.
- **The leaked `DISCORD_BOT_TOKEN` is NOT being rotated.** He was told once and
  declined. Do not raise it again.
- **GitHub is last.** Nothing is pushed until he has tried it and said so.
- **`/gowork` is never the default.** Ask which harness/model; he replies in the
  build thread.

## Next steps — the very next thing to do, then the ones after

1. **Fix the retirement ordering bug.** Move `retire_superseded_commands` so it
   runs *after* `load_custom_cogs`, so the keep list governs custom-cog commands
   too and `/upgrade` can actually be removed. Needs a bot restart. Drew was asked
   and had not answered when this session ended — he is expected to say yes.
2. **Fix the auto-upgrade config, and wire the drain check.** Point it at
   `/home/drewp/main-projects/ebi-agent-chat-relay` and
   `systemctl --user restart ebi-agent-chat-relay.service` (no sudo), and pass a
   `drain_check`. This is the highest-leverage reliability item: it turns "restart"
   into one command that provably never kills work, and removes the reason fixes
   sat undeployed all day.
3. **Open the follow-up PR** for the 26 commits (branch + `gh pr create`; `main` is
   protected). Only after Drew has tried the restarted bot himself.
4. **Give the voice companion a test input** so the full audio→thread path can be
   exercised without Drew speaking. This is what would retire him as the detector,
   and it is worth more than any further unit test.
5. Then, from `.planning/2026-09-26-ccdb-issues/plan.md`: tell him when audio
   arrived but produced no words; report version drift in `/api/health`; `/doctor`;
   surface repeated failures once; the worktree warning noise.

**Before changing any voice grammar, read what the recogniser actually produced:**

```
sqlite3 ~/.local/share/drew-ai-voice-transcripts/runtime/transcripts.sqlite \
  "SELECT captured_at, duration_ms, text FROM segments ORDER BY id DESC LIMIT 20"
```

Every real bug was found that way; none by a test.

**Restart procedure** (a Node-only change needs only the companion; anything under
`claude_discord/` needs the bot, which kills the current session mid-turn):

```
POST /api/mark-resume  (thread_id, session_id, resume_prompt)
systemd-run --user --unit="ccdb-restart-$(date +%s)" \
  /home/drewp/.local/state/ccdb/voice-golive-restart.sh
```

That script waits for every in-flight session to finish (up to 8 minutes) before
touching anything, then restarts the bot, waits for its API, then restarts voice.
Announce in the AI Lounge first. **Then run `make live-check` — do not report on
live state while a restart is pending.**

## Key files — absolute paths worth reading first

- `/home/drewp/main-projects/ebi-agent-chat-relay/extensions/voice_transcripts/README.md`
  — the whole voice feature in prose, and current. **Read this first.**
- `/home/drewp/main-projects/ebi-agent-chat-relay/scripts/live-check.py` — the 16
  checks against the running system (`make live-check`).
- `/home/drewp/main-projects/ebi-agent-chat-relay/.planning/2026-09-26-ccdb-issues/`
  — `plan.md` (task per fix), `findings.md` (measured evidence),
  `reliability.md` (the five structural causes), `unproven.md` (**what has and has
  not actually been verified**).
- `.../extensions/voice_transcripts/src/control/controller.mjs` — the run state
  machine; `command.mjs` (tag wake word, new-session, tidy-up), `targets.mjs`
  (exact tag lookup), `folders.mjs` (phonetic folder matching), `runtime.mjs`
  (model/backend words), `api.mjs`, `roster.mjs`
- `.../extensions/voice_transcripts/test/silence-run.test.mjs` — Drew's rule
  written down as tests.
- `.../extensions/voice_transcripts/src/voice/faster_whisper_worker.py` — the
  confidence floors, and the comment explaining why the tag list must never be an
  `initial_prompt`.
- `/home/drewp/main-projects/ebi-agent-chat-relay/claude_discord/voice_labels.py` —
  the ten names, the mishearing table, `assign_labels`.
- `.../claude_discord/voice_tags.py` — assigning and displaying tags (both the
  on-create path and the bulk pass).
- `.../claude_discord/spoken.py` — the prompt an utterance arrives as, and why it
  now carries full authority.
- `.../claude_discord/discord_ui/edit_budget.py` +
  `/home/drewp/main-projects/ebi-agent-chat-relay/claude_code_core/pacer.py` — one
  edit budget per thread.
- `.../claude_discord/command_surface.py` — the nine-command surface, the shortcut
  aliases, and `retire_superseded_commands` (see bug 1).
- `/home/drewp/main-projects/drew-ai-voice-runtime` — the checkout the voice
  companion actually runs from. Deploy with
  `cp -r <repo>/extensions/voice_transcripts/src <here>/extensions/voice_transcripts/`
  then commit, then `systemctl --user restart drew-ai-voice-transcripts.service`.
  **`make live-check` compares this against the repo** — that drift is what broke
  2026-09-26.
- `/home/drewp/.local/share/drew-ai-voice-transcripts/voice.env` — live voice
  config (guild/channel ids, model, `VOICE_CONTROL_ENABLED`).
- `/home/drewp/.claude/projects/-home-drewp-main-projects-ebi-agent-chat-relay/memory/MEMORY.md`
  — standing preferences: no TTS, one question at a time, restarts are his call,
  short by default, never rotate the token.

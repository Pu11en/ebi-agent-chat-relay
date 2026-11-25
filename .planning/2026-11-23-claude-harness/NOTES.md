# Claude harness tune-up, 23 November 2026

Requested by Drew in Discord thread 1574456816476094616 ("use fable to improve the
discord harness for claude"). Notes for agents.

## Done and verified

- **Bot survives a runaway child.** At 10:18 a `gitleaks` scan started by a session
  reached 16 GB, the kernel killed it, and systemd (default `OOMPolicy=stop`) stopped
  the whole bot; two sessions were cut off and resumed. Added
  `~/.config/systemd/user/ebi-agent-chat-relay.service.d/oom.conf`:
  `OOMPolicy=continue`, `MemoryMax=75%` (about 14 GB), `MemorySwapMax=1G`. Applied with
  `daemon-reload` only; live values confirmed in `systemctl --user show` and the cgroup
  files, same main PID. Undo: delete that file, `systemctl --user daemon-reload`.
  The repo template `discord-bot.service` carries `OOMPolicy=continue` too.
- **Plain-folder briefing.** Sessions assigned `/home/drewp/main-projects` (not a Git
  checkout) and sharing it were told "isolation is REQUIRED ... create
  `.worktrees/wt-<id>`", which is impossible there. `claude_discord/concurrency.py` now
  detects an existing folder outside any checkout and briefs it accordingly. Unknown
  paths and real checkouts keep the old wording. Tests in
  `tests/test_concurrency_other_sessions.py`.
- **`make verify` from a Discord session.** `EBIBOT_WORKING_DIR` leaked from the bot
  into tests; `tests/conftest.py` now scrubs `EBIBOT_*`. Full verify: 6394 passed.
- **GLM off.** `.env` `CCDB_ENABLED_BACKENDS=claude,codex` (was `claude,codex,glm`),
  per Drew's rule of 28 October 2026. Backup `.env.bak-1795451403-glm-off`. No open
  session used glm. `ZAI_API_KEY` is still in `.env`; removing it is Drew's call.

Merged to local `main` as 44aa3ec (branch `fix/claude-harness-20261123`). Not pushed.

## Not yet live

The briefing fix and the GLM change load at the next bot restart. The bot was not
restarted because another session was running. The memory guard is already live.

## Checked and found fine

- Prompt caching across turns: the per-turn briefing does not force the conversation
  to be re-sent uncached (12 later-turn requests sampled: about 88k tokens read from
  cache against 2.5k written).

## Seen, not changed

- The project catalog does not return this repo for "discord" or "ccdb"; it matches
  folder names only, and the folder is `ebi-agent-chat-relay`.
- `/api/sessions` reports `model: null` for sessions that run with `--model fable`.

## Ideas from three videos Drew sent (23 Nov, advice only, nothing built)

Sources: Eric Tech "Make Claude Code 100x smarter" (Jz4QT0vH-MU), Matt Pocock
"ship a 21,000-line feature with mattpocock/skills" (jVBlkOF8sHk), The Next New Thing
business-tools roundup (-rcNy4nN2lM, not relevant to the bot). Transcripts:
~/.local/state/ccdb/yt-ideas-20261123/out/transcripts.txt

Facts measured for these ideas:
- Context nudge fires at 50/75/90 % of the window; Fable/Opus sessions report a
  1,000,000-token window, so the first nudge comes at 500k. Max seen: 877k.
  Matt puts the "dumb zone" at roughly 150k. Proposal: absolute steps (150k/300k/500k).
- Per-turn briefing is about 9-10k chars (~2.3-2.4k tokens): lounge rules 2.6k chars,
  10 recent lounge posts, concurrency notice ~2-2.7k, file delivery, catalog, close.
  It uses MANDATORY/MUST/CRITICAL/⚠️; Eric cites Anthropic docs that shouting makes the
  model over-apply rules. Proposal: cut it to about a third, no shouting, and only
  lounge posts that touch the same folder.
- Effort: settings `effort.global.claude=high`. Proposal: medium default, high for
  review/verification turns.
- discord-flow-review/PLAN.md (Sept) is a retro plan; scripts/ and reports/ are
  still empty. Matt's retro skill is the same idea; it needs Drew's go (paid tokens).
- Matt's ratchet: turn each repeated review complaint into a test or lint rule, not
  more prompt text (today's worktree fix is an example).

## Second round: better videos (23 Nov, advice only)

Searched ~80 videos; read 8 transcripts (in ~/.local/state/ccdb/yt-ideas-20261123/search/tx2/).
Best: Boris Cherny at YC qyPCVqFUyDo, Dex Horthy context engineering IS_y40zY-hc,
Nate Herk on token limits 0RF9ml43ups. Channels videos (1NnpC6NlNmg, wrMtFyzOoGk):
no reason to switch (one desk session, only while open, research preview).

Measured over 63 later-turn requests in 60 recent sessions: 52 of 55 follow-ups within
55 minutes hit the cache, so changing lounge posts in the briefing are NOT a major cache
breaker (a reader claimed they were). Returns after more than an hour do miss: one thread
(a80b817d) re-read 330k-366k tokens uncached on several returns.

New ideas, ranked: cold-cache nudge on big threads after >1 h idle; handoff file gets
"tried and failed, don't retry" plus file:line pointers (claude_code_core/context_nudge.py
handoff_prompt); "off track, start over" button; cut the briefing Boris-style (delete,
add back only lines Claude repeatedly trips on) with a small replay test as a gate;
warn when /model or capacity fallback switches model on a big thread (cache reset);
/gowork skeptic check of reviewer objections and a read-only research map; recurring
cleanup routines as PRs (recurring cost, needs Drew's OK).

## 23 Nov, round 3: Drew said no to items 1 (strip keys) and 2 (backup push); yes to 3, 5, 6; investigate 4

### Memory (item 4), root cause
- Two OOM kills today, both `gitleaks git` run by the pump.fun session on meme-explorer
  (10:18 at 16 GB stopped the bot; 10:22 at 15 GB, after oom.conf, bot stayed up).
- The repo is only 36 MB packed, but 215 commits keep re-saving big generated JSON
  (largest 17.7 MB, one line). Full history as diff text: 1.47 GB, 52.6M lines.
  `gitleaks dir` (current files): 78 MB RSS, 2 s, no leaks. `gitleaks git
  --max-target-megabytes 2` under a 3 GB scope still hit 3 GB and was killed (only it).
- Normal use: bot 60 MB, each Claude session ~250-270 MB + ~50 MB helpers.
- Unit memory.current ~14 GB at 11:00 was ~13 GB reclaimable file cache from the other
  session's GitHub release uploads (anon 0.7 GB, dirty 0, pressure ~0). memory.events:
  max 19901 (reclaim at cap), oom 17, oom_kill 1.
- `systemd-run --user --scope -p MemoryMax=...` works here (tested): a per-session cap
  is feasible. Proposed, not built.
### Session limit (item 5): live value is 10 from concurrency.conf; .env's 3 was dead
  (load_dotenv does not override). Replaced with a pointer comment; backup
  .env.bak-*-session-limit. Adaptive mode not used: it governs gowork only and would count
  file cache as used memory.
### Status (item 6): merged 24110dc; "Waiting on you" notice. Live after /restart.
### Baseline (item 3): baseline-2026-11-23.json (14 days, 16 Discord Claude sessions,
  126 person messages): median 115k tokens/turn, 35% of turns past 150k, 14 uncached
  re-reads = 3.07M tokens, 13 interruptions, 8 corrections, 1 status check.
  Re-run: python3 -I scripts/usage_baseline.py --days 14 --out <file>

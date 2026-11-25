# Your slash commands — all 38, and what B would do

## ⚠️ First, a correction

I told you 43 a moment ago. **The real number is 38.** Several of the ones I counted (`/list`, `/ps`, `/pull`, `/rm`, `/show`, `/use`, `/status`) are options *inside* `/ollama`, not commands of their own. My count was wrong and I'd rather say so than let you decide on a bad number.

## ✅ B keeps these 12

- **`/new`** — start a session in a folder
- **`/cd`** — same thing, faster: type a few letters of the folder name
- **`/cdnew`** — the old name for `/cd`, hidden from `/help`, kept so your reflex still works
- **`/sessions`** — find a session, then open, close, or start another in its folder
- **`/settings`** — the settings this computer supports
- **`/help`** — what works where you are
- **`/switch`** — change AI and model in one step
- **`/stop`** — stop the running session, keep the conversation
- **`/close`** — wrap up and archive a session without losing it
- **`/session`** — fork, rewind, compact, clear, context or goal, all under one command
- **`/gowork`** — work through a plan, one task at a time
- **`/stopwork`** — stop `/gowork` after the current task

⚠️ **I added `/stopwork` to your B.** You picked "the nine plus `/gowork`", but that would have left you able to *start* a build and not stop it. That's a trap, so I kept its off-switch with it.

## ⬜ B removes these 26

### Already covered by something you're keeping
- **`/backend`**, **`/model`** — `/switch` does both in one step
- **`/clear`**, **`/compact`**, **`/context`**, **`/fork`**, **`/rewind`**, **`/goal`** — all six live inside `/session` already
- **`/launcher`** — the folder/session buttons, which `/new` and `/sessions` reach anyway

### Things you have never used in front of me
- **`/ask`** — send one anonymised question to an outside model
- **`/effort`** — how hard the AI thinks
- **`/engine-status`** — whether a usage line prints after each turn
- **`/ollama`** — inspect the local model runtime (its 7 options go with it)
- **`/resume`**, **`/resume-info`** — reopen an old session, or get the command to
- **`/search`** — find a past thread by keyword
- **`/skill`** — run a named skill
- **`/sync-sessions`**, **`/sync-settings`** — pull sessions in from the command-line tool
- **`/tools-show`**, **`/tools-set`**, **`/tools-reset`** — which tools the AI may use
- **`/upgrade`** — trigger a package upgrade by hand
- **`/usage`** — your rate-limit usage and weekly activity
- **`/worktree-list`**, **`/worktree-cleanup`** — the temporary work folders

## ⚠️ Worth knowing before you decide

- **Nothing is deleted.** This only hides them from Discord's `/` menu. Flip the switch back and all 38 return.
- **`/search`** is the one I'd think twice about. You asked me to find your politics notes today — `/search` is the typed version of that.
- **`/usage`** tells you how much of your AI plan you've burned. You swap plans often, so you may want it.
- **`/skill`** runs your skills by name. You have a lot of them.

## ⏳ What happens next

Say which of the 26 you want back and I'll add them, then turn it on. Nothing changes until you do.

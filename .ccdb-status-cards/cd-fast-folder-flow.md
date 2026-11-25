# Starting a session in a folder is now one step

## ⏳ What changed for you

- **Type `/cd` and the folder list is already there** — your most recent folders first, then your favorites, then every project inside your main projects folder.
- **Keep typing to narrow it.** Capitals, spaces and dashes don't matter, and letters can be scattered: `echat` finds **ebi-agent-chat-relay**, `lockin` finds **Lockin AI**.
- **Pick it and the session opens.** No menus, no Favorites → Recent → Browse → Start here.
- **`/cdnew` still works** — same command, the old name you remember.
- **`/new` also accepts a folder now.** Type one and it skips its menu; leave it empty and you get the old buttons.
- You can still **paste a full folder path** even if it was never scanned.

## ✅ New sessions move to Control Center

- New session threads were being created under **#workers**, which is why they were hard to find.
- They will now appear under **#control-center**, where you start them.
- This is one setting on this computer, so it is easy to flip back if you prefer workers.

## ⚠️ Not live until the bot restarts

- Everything above is **built, tested and saved locally** on a branch — the running bot is still on the old code.
- The bot needs a **restart** to pick up the new command and the channel change. I did not restart it, because you decide when that happens.
- Nothing is on GitHub yet; that is a separate yes from you after you have tried it.

## ✅ The project is also faster to work in

- **Tests now run in about 55 seconds instead of 4 minutes** (they run in parallel). One command, `make verify`, does the formatting, linting, type checks and tests together.
- **Tests no longer fail for fake reasons.** Because the bot runs on this same machine, its settings leaked into the tests and made about **45 of them fail** even though nothing was broken. Every AI session wasted time on that. The tests now start from a clean slate.
- **The project's instructions file says this up front**, so the next AI session starts fast instead of rediscovering it.
- One test still fails on this machine only (a deploy-rollback check). It is unrelated, was already failing before today, and is now written down as known.

## ⬜ What I'd do next

- Restart the bot so you can try `/cd` in Discord.
- If it feels right, put it on GitHub.
- If the list ever shows the wrong thing first, tell me what you typed and what you expected — the ranking is one small file now, easy to tune.

# How to make this much more reliable

## ⚠️ First: 6,002 tests passed all day while it was broken

So "write more tests" is not the answer. Today's failures weren't random — **five causes** produced all of them, and the fixes are small.

## ⚠️ Cause 1: What's running isn't what was tested

The voice fix was **written, committed, and never actually installed**. The running recogniser was an old copy. That's the whole reason voice was unusable today — over a fix that already existed. I found it by hand, comparing file fingerprints.

**Right now:** the bot started at **10:32** and the code is **11 commits ahead of it**. Nothing anywhere tells you that.

**Fix:** the bot reports what version it's actually running versus what's on disk, and says so in Discord when they differ. Small change, prevents this entire category.

## ⚠️ Cause 2: The safe-restart button exists — and is wired to nothing

This is the big one. There's already code that waits for every session to finish before restarting, so nothing gets killed. On this machine it **cannot run**:

- It's pointed at a folder that **doesn't exist** (`~/discord-bot`)
- It restarts a service that **doesn't exist** (`discord-bot.service`)
- It uses the wrong kind of service entirely (system, not user)
- **The "wait until idle" check was never plugged in**

**So the one thing built to make restarts safe has never worked here.** That's *why* restarting feels dangerous, and why fixes pile up — four did today, which is how the stale voice worker survived all day.

**Fix:** point it at the real service and plug in the idle check. Then "restart when idle" is one command that provably never kills your work, and deploying stops being a decision you have to make.

## ⚠️ Cause 3: Failures are silent, or buried in a log nobody reads

- **467** identical errors about a missing to-do script
- **6,012** rejections from Discord
- **531** warnings about the same leftover folders

The quiet ones are worse: a rename was **skipped rather than attempted**, so a stale tag sat there forever. Audio that produces no words says nothing, so you repeat yourself not knowing why.

**Fix:** a repeated failure says so **once** in Discord with a count, then shuts up. A log line isn't a report.

## ⚠️ Cause 4: Rules were written down but never checked

Every one of these was a stated rule, and every one was broken:

- "a closed session holds no voice tag" → **25 of 26 tags** were held by dead sessions
- "one tag, one thread" → two threads both said `[bravo]`
- "what's deployed matches what's committed" → false for hours
- "closed sessions aren't listed as live" → all of them were

**Fix:** a `/doctor` command that checks these against the **live** system and prints pass/fail. A few lines each. **Best value of anything here** — it turns "Drew notices and complains" into "the bot tells you first".

## ⚠️ Cause 5: The bugs live where tests can't reach

All four real bugs today were in places a fake can't imitate: installed-vs-written code, Discord's **actual** limits (it counts per thread, the code counts per message — 15 messages at once is **3.7x over**), the recogniser's **actual** behaviour, and state that piled up over weeks (314 sessions, 26 tags, 8 stale folders).

**Fix:** a few checks that run against the real thing instead of a mock.

## ⬜ The order I'd do it in

1. **Fix the restart wiring** — makes deploying safe and routine, unblocks everything else ⬜
2. **Report version drift** — this alone would have prevented today ⬜
3. **`/doctor`** — the four rules, checked for real ⬜
4. **Surface repeated failures once** — kills the 467 / 6,012 / 531 noise ⬜
5. **The rate-limit fix** — one update budget per thread ⬜
6. **Two real-world checks** — speech confidence, and rejections per answer ⬜

**Steps 1 to 3 are small, and together they would have caught or prevented every single thing that went wrong today.**

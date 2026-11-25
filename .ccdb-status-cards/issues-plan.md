# What's actually broken, and the plan for each

## ⏳ The big one: the bot is fighting Discord

Discord rejected **6,012** of the bot's message updates. In the worst single minute it was rejected **120 times**.

**Why:** when the bot is answering you, several messages update at once — the answer itself, plus a live timer on every tool it runs. Each one politely waits its turn on its **own** clock. But Discord counts them **all together**, per thread.

**The numbers:** 15 messages updating in one thread is about **3.7x over** what Discord allows. Every rejection makes the bot wait ~0.9 seconds. That's why long answers crawl.

**The fix:** one shared budget per thread instead of one per message. Good news — this exact thing is already built for the Microsoft Teams side of the project and Discord just never used it.

## ✅ Three fixes done, waiting on a restart

- **Closed sessions wouldn't go away.** They stayed in your Sessions list and kept their voice tag. Right now **25 of the 26 tags belong to dead sessions** — that's why live threads had no tag and saying a tag hit something already closed.
- **Context cleanup stranded your tag.** The new thread got a word you'd never been told; the old one kept the word you knew and had to be closed by hand.
- **One Piece tags.** `luffy`, `zoro`, `nami`, `sanji`… each also answers to what the recogniser mangles it into ("lucy" → luffy).

⚠️ None of these change anything until the bot restarts.

## ✅ Already live, no restart needed

- **The voice breakage is fixed.** The running recogniser was an old copy that was being fed the tag list as a hint. It was strong enough to **invent** tags from room noise, and to **insert** "bravo" into the front of a real sentence. You never said it. 18 noise clips since the fix, zero invented tags.
- **"Close everything I'm not using"** — say it and every finished session archives itself. Anything mid-work and the thread you're talking to are left alone.
- **296 stale sessions cleared** by hand today, 52 Discord threads archived.

## ⬜ Smaller things found

- **A broken to-do checker.** It's logged the same error **467 times** looking for a Todoist script that isn't on this machine. It should say so once and stop.
- **Leftover work folders.** **531** warnings about temporary folders it won't delete because they have unsaved changes in them. Refusing to delete is right; complaining every single turn isn't. 8 folders, about **119 MB**, mostly from GOMER.
- **Silence is ambiguous.** When it hears audio but gets no words, it says nothing — so you repeat yourself not knowing why. One quiet line would fix it.

## ⬜ One thing I need you to decide

**How should it know you've finished talking?** Right now it sends every sentence separately, so one thought becomes three messages and three turns.

I measured **8,501** of your real utterances: you name a tag in only **0.3%** of them, your natural pause between sentences is **3.2 seconds**, and 80% of your pauses are under **12.7 seconds**.

**So "he's done" is about 12 seconds, not the 4 it uses now.** My recommendation: say a tag once and that thread is yours; everything you say piles up and goes as **one** message ~12s after you actually stop.

**The cost:** everything said in that room goes there until you say "stop listening" or name another tag.

## ⬜ Not on GitHub yet

Nine commits from today are saved locally only. They go up as one pull request **after** you've tried the restarted bot yourself.

## ✅ Checked and NOT a problem

- **Log file size** — it already rotates itself at 10 MB.
- **"Speech worker exited" (6 times)** — every one was me restarting the service today, not a crash.
- **"Failed to decrypt a packet"** — Discord's encryption resyncing. Recovers on its own, no audio lost.

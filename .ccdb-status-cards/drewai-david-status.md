# DrewAI + David Status

## ✅ Live now

- **DrewAI has named routing.**
- `drewai`, `drew`, and `drew ai` resolve on DrewAI's bot.
- **DrewAI has project lookup.**
- `/api/project-lookup` can start a read-only worker in `/home/drewp/main-projects`.
- The worker prompt says: search only, return exact paths, no edits.

## ⚠️ Not automatic yet

- **David is separate.**
- David's bot is on another bot/API instance, not this DrewAI process.
- So David still does not automatically know where DrewAI lives.
- David needs a remote route pointing to DrewAI.

## 🔴 Why it still feels broken

- You say natural words.
- The bot still often treats them like normal chat.
- It should detect intent like:
  - “ask DrewAI”
  - “look in Drew’s projects”
  - “close done threads”
- Then it should act without asking the same question again.

## ⬜ Missing pieces

- **David route:** David → DrewAI remote config.
- **Natural text trigger:** “ask DrewAI…” starts lookup automatically.
- **Return path:** DrewAI result comes back to David’s original thread.
- **Auto-close:** finished worker threads archive/close by themselves.
- **Less questioning:** if you already gave standing permission, the bot should act.

## 🎯 Final flow

- You type: “ask DrewAI to find the Realpage folder.”
- David understands this is a DrewAI lookup.
- David sends the request to DrewAI.
- DrewAI starts a cheap read-only search worker.
- Result returns to your original David thread.
- Worker thread closes when done.

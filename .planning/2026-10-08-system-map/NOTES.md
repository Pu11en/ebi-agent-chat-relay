# Lockin AI system map and redesign (started 2026-10-08)

Goal: map how Lockin AI works today, then design a cleaner target system with Drew,
one question at a time, before any code changes. Read-only so far.

## Files

- `lockin-today.excalidraw`: today's system (open in Excalidraw at http://localhost:3001).
- `lockin-today.png`: rendered picture of the same diagram.
- `lockin-blueprint.*` (round 2): service blueprint — 5 phases over time x 5 lanes
  (you, Discord, bot, AI worker, support), labelled arrows, problems row, key.
- `lockin-message-flow.*` (round 2): BPMN-style flow of one message with every
  failure branch (archived, busy, 10-session limit, capacity, 5-min timeout, files, restart).
- `excal.py` + `blueprint.py` / `message_flow.py` / `build_diagram.py` (round 1) regenerate
  the `.excalidraw` files; edit the Python, not the JSON.
- Style rules used: C4 (title, key, label every arrow), NN/g service blueprint (lanes,
  lines of interaction/visibility, time), BPMN (straight normal path, branches for failures).
  Render: `uv run python render_excalidraw.py <file>` in
  `~/main-projects/systems-thinking/vendor/excalidraw-diagram-skill/references`.

## Today, in one paragraph

You type in #control-center, use /cd or a launcher button, reply in a thread, talk through
Jester or attach files. `claude_chat.py` routes the message; `_run_helper.py` queues it
(max 10 at once), adds lounge notes and picks an engine (Codex main, Claude backup,
DeepSeek/GLM, Ollama). The engine runs as a CLI in the project folder and streams back
replies, tool cards, question buttons and requested files. sessions.db remembers
thread = session; the control API on :9876 serves lounge, claims, close and spawn;
systemd, a health timer and a Windows task keep it alive.

## Known problems (numbers match the diagram)

1. Too many ways in: /cd, /cdnew, /new; four resume paths; ~40 commands in the menu.
2. Files only arrive when the prompt contains words like "send me" (`prompt_builder.py`).
3. Two project finders (launcher scanner and catalog); work can land in the wrong folder.
4. WSL keep-alive does not survive reboot, sleep or `wsl --shutdown`.
5. 216 rate-limit warnings since Oct 7 when adding Drew to threads (`_ensure_thread_members`).
6. Sprawl: ~79k lines; Go Work vs feature workflow (two copies), Teams, 13 handoff modules,
   three voice codebases; planning in five places; 49 unpushed commits.
7. Discord's 7-day auto-archive closes sessions silently.

## Decisions Drew already made (do not re-ask)

See `docs/usable-product-decisions-2026-09-29.md`. Key ones: visible thread = open session;
archive = closed; never post into archived threads; Codex main, Claude backup; no TTS;
no pushing or restarts without Drew; one lettered multiple-choice question at a time.

## Next

Design interview for the target system, step by step: purpose, then each step's trigger,
input, action, tool, output, failure path and human hand-off. Record answers below.

## Interview log

(none yet)

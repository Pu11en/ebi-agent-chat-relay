"""Builds lockin-blueprint.excalidraw: Lockin AI today as a service blueprint."""

from __future__ import annotations

from pathlib import Path

from excal import BODY, RED, SUB, TITLE, Canvas

cv = Canvas()
X0, COL, BOX_W = 300, 420, 360
LANES = {  # lane key: (y, height, label, colour kind)
    "you": (230, 100, "YOU\nwhat you do", "you"),
    "see": (390, 100, "DISCORD\nwhat you see", "see"),
    "bot": (550, 100, "EBI BOT\nbehind the scenes", "bot"),
    "ai": (690, 100, "AI WORKER\ndoes the work", "ai"),
    "support": (850, 100, "SUPPORT\nmemory & upkeep", "support"),
}
PHASES = ["1. START A SESSION", "2. ASK", "3. AI WORKS", "4. GET RESULTS", "5. CLOSE / COME BACK"]
TIME = ["~5 seconds", "seconds", "1–30 minutes", "end of each turn", "any time · 7-day limit"]

# Each phase: lane -> box text. Missing lane = nothing happens there.
CELLS = [
    {
        "you": "Type 'session about X'\nor /cd <folder>",
        "see": "New thread opens with\nwelcome + project links",
        "bot": "Find the folder, make\nthe thread, give voice tag",
        "support": "Project finder (two!)\nsessions.db: new row",
    },
    {
        "you": "Write a message\n(+ files or voice)",
        "see": "'Thinking' status\n+ red Stop button",
        "bot": "Queue it: 1 turn per thread,\n10 at once; add lounge notes",
        "support": "Control API :9876\nlounge · claims · sessions",
    },
    {
        "you": "Wait — or keep typing\n(it waits in line)",
        "see": "Live text, tool cards,\nquestion buttons",
        "bot": "Pick engine, stream\neach event to Discord",
        "ai": "Codex (main) or Claude\n(backup) in project folder",
        "support": "Keep-alive: systemd +\nhealth check + Windows task",
    },
    {
        "you": "Read the answer,\nopen the files",
        "see": "Final reply +\nfile uploads",
        "bot": "Upload files listed in\n.ccdb-attachments",
        "ai": "Lists file paths in\n.ccdb-attachments",
        "support": "sessions.db saves\nsession id + summary",
    },
    {
        "you": "Say 'close' or /close;\nlater, reply to reopen",
        "see": "Thread archived;\nreopens when you reply",
        "bot": "Stop the run, free the\ntag; resume with memory",
        "ai": "Continues same session\n(same engine only)",
        "support": "pending_resumes:\nfinishes work after restart",
    },
]
# Pain points per phase, with the problem number from the first map.
PAINS = [
    ("1", "3 ways to start (/cd /cdnew /new);\n2 project finders → wrong folder"),
    ("5", "216 rate-limit warnings when\nadding you to threads"),
    ("4", "5 min of silence = timeout;\nWSL dies on reboot or sleep"),
    ("2", "Files only arrive if you\nsay 'send me' or 'attach'"),
    ("7", "4 ways to resume; Discord's\n7-day archive closes silently"),
]

cv.text("title", 40, 24, "Lockin AI — service blueprint (how it works today)", 30, TITLE)
cv.text("sub", 40, 66, "Read left to right over time; top to bottom from what you see to what is "
        "hidden. Red = known problems. Oct 8, 2026.", 16, BODY)

# Time row and phase headers
cv.text("time_h", 40, 160, "TIME", 16, SUB)
for i, (phase, t) in enumerate(zip(PHASES, TIME)):
    x = X0 + i * COL
    cv.text(f"ph{i}", x, 120, phase, 19, TITLE)
    cv.text(f"tm{i}", x, 160, t, 15, BODY)

# Lane labels and boxes
for key, (y, h, label, kind) in LANES.items():
    cv.text(f"lane_{key}", 40, y + 22, label, 16, TITLE)
    for i, cells in enumerate(CELLS):
        if key in cells:
            cv.shape(f"{key}{i}", X0 + i * COL, y, BOX_W, h, cells[key], kind, fs=14)

# The three blueprint lines
W = X0 + 5 * COL - 40
cv.line("l_inter", 40, 360, W, dashed=True)
cv.text("l_inter_t", 40, 340, "line of interaction", 12, BODY)
cv.line("l_vis", 40, 520, W, width=3)
cv.text("l_vis_t", 40, 500, "line of visibility — below here you can't see it", 12, BODY)
cv.line("l_int", 40, 820, W, dashed=True)
cv.text("l_int_t", 40, 800, "line of internal support", 12, BODY)

# Flow between phases along your lane
for i in range(4):
    cv.arrow(f"next{i}", f"you{i}", f"you{i + 1}", "rl", color="#c2410c")

# Vertical hand-offs, labelled with what travels
DOWN = [
    (0, "you", "see", "slash command"), (0, "see", "bot", "Discord event"),
    (0, "bot", "support", "look up folder"),
    (1, "you", "see", "message"), (1, "see", "bot", "on_message"),
    (1, "bot", "support", "read lounge notes"),
    (2, "bot", "ai", "prompt via stdin"),
    (4, "you", "see", "/close or reply"), (4, "see", "bot", "archive event"),
    (4, "bot", "ai", "resume session id"),
]
for i, src, dst, label in DOWN:
    cv.arrow(f"d{i}{src}{dst}", f"{src}{i}", f"{dst}{i}", "bt", label=label, lx=10, ly=4)
UP = [
    (2, "bot", "see", "edits every ~1.5 s"),
    (3, "bot", "see", "uploads"),
    (3, "ai", "bot", "file paths"),
]
for i, src, dst, label in UP:
    cv.arrow(f"u{i}{src}{dst}", f"{src}{i}", f"{dst}{i}", "tb", label=label, lx=10, ly=4)

# Problems row
cv.text("pain_h", 40, 1000, "PROBLEMS", 16, RED)
for i, (n, text) in enumerate(PAINS):
    x = X0 + i * COL
    cv.flag(f"pf{i}", x, 995, n)
    cv.text(f"pt{i}", x + 44, 995, text, 14, RED)

# Key
kx, ky = X0, 1090
cv.text("key_h", 40, ky, "KEY", 16, SUB)
for j, (kind, label) in enumerate([
    ("you", "you"), ("see", "what you see"), ("bot", "bot"), ("ai", "AI worker"),
    ("support", "support"), ("error", "problem #"),
]):
    cv.shape(f"key{j}", kx + j * 260, ky, 30, 22, "", kind)
    cv.text(f"keyt{j}", kx + j * 260 + 40, ky + 2, label, 14, BODY)
cv.text("key_arrows", kx, ky + 36, "Arrow labels say what travels between steps. "
        "Boxes in a column happen at the same time.", 13, BODY)

cv.save(Path(__file__).with_name("lockin-blueprint.excalidraw"))

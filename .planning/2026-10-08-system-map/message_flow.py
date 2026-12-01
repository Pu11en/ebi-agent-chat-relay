"""Builds lockin-message-flow.excalidraw: every path one message can take (BPMN style)."""

from __future__ import annotations

from pathlib import Path

from excal import BODY, RED, SUB, TITLE, Canvas

cv = Canvas()
MID = 390  # happy path runs along this line
DW, DH, RW, RH = 180, 130, 210, 90


def decision(eid: str, x: float, label: str) -> None:
    cv.shape(eid, x, MID - DH / 2, DW, DH, label, "decision", "diamond", fs=13)


def step(eid: str, x: float, label: str, kind: str = "bot", y: float = MID - RH / 2) -> None:
    cv.shape(eid, x, y, RW, RH, label, kind, fs=13)


cv.text("title", 40, 24, "One message, start to finish — every path", 30, TITLE)
cv.text("sub", 40, 66, "BPMN style. The straight middle line is the normal path; everything "
        "that branches off is what happens when something goes wrong.", 16, BODY)
cv.text("happy", 40, MID - 120, "NORMAL PATH", 16, SUB)
cv.text("side", 40, MID + 150, "WHEN SOMETHING\nGOES WRONG", 16, RED)

# Normal path
cv.shape("start", 40, MID - 40, 130, 80, "You send\na message", "you", "ellipse", fs=13)
decision("arch", 230, "Thread\narchived?")
decision("busy", 480, "AI already\nbusy here?")
decision("full", 730, "10 sessions\nrunning?")
step("run", 980, "AI worker runs\n(Codex, or Claude\nas backup)", "ai")
decision("cap", 1260, "Engine out\nof capacity?")
decision("quiet", 1510, "Silent for\n5 minutes?")
step("stream", 1760, "Stream reply\ninto the thread")
decision("files", 2040, "Did you say\n'send me'?")
step("upload", 2290, "Upload the\nfiles")
step("save", 2570, "Save session\n(memory)", "support")
cv.shape("end", 2850, MID - 40, 150, 80, "Reply done,\nwaits for you", "see", "ellipse",
         fs=13)

for i, (a, b) in enumerate([
    ("start", "arch"), ("arch", "busy"), ("busy", "full"), ("full", "run"), ("run", "cap"),
    ("cap", "quiet"), ("quiet", "stream"), ("stream", "files"), ("files", "upload"),
    ("upload", "save"), ("save", "end"),
]):
    is_no = a in {"arch", "busy", "full", "cap", "quiet"}
    label = "no" if is_no else ("yes" if a == "files" else "")
    cv.arrow(f"h{i}", a, b, "rl", label=label, color="#1e3a5f", lx=-10)

# Branches below the line
LOW = MID + 170
step("reopen", 220, "Un-archive and\nreopen with memory", y=LOW)
cv.arrow("b_arch", "arch", "reopen", "bt", label="yes", lx=8, ly=-8, color="#b45309")
cv.arrow("b_reopen", "reopen", "busy", "rl", via=[(455, LOW + RH / 2), (455, MID)],
         color="#1e3a5f")

step("queue", 470, "Wait in line behind\nthe current turn", y=LOW + 150)
cv.arrow("b_busy", "busy", "queue", "bt", via=[(570, LOW + 40)], label="yes", lx=8, ly=-30,
         color="#b45309")
cv.arrow("b_queue", "queue", "full", "rl", via=[(705, LOW + 150 + RH / 2), (705, MID)],
         color="#1e3a5f")

step("wait", 720, "Shows 'Waiting for\ncapacity' until free", y=LOW + 300)
cv.arrow("b_full", "full", "wait", "bt", via=[(820, LOW + 120)], label="yes", lx=8, ly=-40,
         color="#b45309")
cv.arrow("b_wait", "wait", "run", "rl", via=[(955, LOW + 300 + RH / 2), (955, MID)],
         color="#1e3a5f")

step("fallback", 1250, "Wait, or switch to\nthe backup engine", y=LOW)
cv.arrow("b_cap", "cap", "fallback", "bt", label="yes", lx=8, ly=-8, color="#b45309")
cv.arrow("b_fallback", "fallback", "run", "lb", via=[(1085, LOW + RH / 2)], color="#1e3a5f")

cv.shape("timeout", 1495, LOW, 210, 100, "STOPS: 'Session\ntimed out — send\na message'",
         "error", "ellipse", fs=13)
cv.arrow("b_quiet", "quiet", "timeout", "bt", label="yes", lx=8, ly=-8, color=RED)

cv.shape("nofiles", 2030, LOW, 200, 100, "No files sent\n(even if made)", "error", "ellipse",
         fs=13)
cv.arrow("b_files", "files", "nofiles", "bt", label="no", lx=8, ly=-8, color=RED)
cv.arrow("b_nofiles", "nofiles", "save", "rb", via=[(2675, LOW + 50)], color="#1e3a5f",
         dashed=True)

step("retry", 2290, "Upload fails?\nRetry next turn\n(may send twice)", "note", y=LOW + 160)
cv.arrow("b_upload", "upload", "retry", "bt", label="fails", lx=8, ly=-8, color=RED,
         dashed=True)

# Bot restarts mid-turn (above the line)
HIGH = MID - 230
cv.shape("restart", 960, HIGH, 250, 70, "Bot restarts mid-turn", "error", "ellipse", fs=13,
         dashed=True)
cv.text("restart_t", 1230, HIGH + 8, "Turn saved in pending_resumes;\nit restarts by itself "
        "after boot", 13, BODY)
cv.arrow("b_restart", "restart", "run", "bt", color=RED, dashed=True, label="resumes",
         lx=8, ly=-10)

# Problem pins
cv.flag("p2", 2195, MID - 75, 2)
cv.flag("p4", 1670, MID - 75, 4)

# Key
ky = LOW + 450
cv.text("key_h", 40, ky, "KEY", 16, SUB)
for j, (kind, form, label) in enumerate([
    ("you", "ellipse", "start"), ("decision", "diamond", "yes/no check"),
    ("bot", "rectangle", "bot step"), ("ai", "rectangle", "AI step"),
    ("support", "rectangle", "memory"), ("see", "ellipse", "good end"),
    ("error", "ellipse", "bad end / problem #"),
]):
    cv.shape(f"key{j}", 200 + j * 340, ky - 4, 34, 28, "", kind, form)
    cv.text(f"keyt{j}", 244 + j * 340, ky, label, 14, BODY)
cv.text("key_n", 200, ky + 40, "Dashed = rare or side path. Problem numbers match the "
        "blueprint: 2 = files need magic words, 4 = timeouts / keep-alive.", 13, BODY)

cv.save(Path(__file__).with_name("lockin-message-flow.excalidraw"))

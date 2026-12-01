"""Builds lockin-today.excalidraw: the Lockin AI system as it works on 2026-10-08."""

from __future__ import annotations

import json
from pathlib import Path

C = {
    "start": ("#fed7aa", "#c2410c"),
    "end": ("#a7f3d0", "#047857"),
    "process": ("#93c5fd", "#1e3a5f"),
    "hero": ("#3b82f6", "#1e3a5f"),
    "decision": ("#fef3c7", "#b45309"),
    "ai": ("#ddd6fe", "#6d28d9"),
    "store": ("#dbeafe", "#1e40af"),
    "extra": ("#dbeafe", "#1e40af"),
    "error": ("#fecaca", "#b91c1c"),
}
TITLE, SUB, BODY, ONLIGHT = "#1e40af", "#3b82f6", "#64748b", "#374151"

els: list[dict] = []
by_id: dict[str, dict] = {}
seed = [1000]


def _base(kind: str, eid: str, x: float, y: float, w: float, h: float) -> dict:
    seed[0] += 1
    e = {
        "type": kind, "id": eid, "x": x, "y": y, "width": w, "height": h,
        "strokeColor": "#1e3a5f", "backgroundColor": "transparent", "fillStyle": "solid",
        "strokeWidth": 2, "strokeStyle": "solid", "roughness": 0, "opacity": 100,
        "angle": 0, "seed": seed[0], "version": 1, "versionNonce": seed[0] * 7,
        "isDeleted": False, "groupIds": [], "boundElements": None, "link": None,
        "locked": False,
    }
    els.append(e)
    by_id[eid] = e
    return e


def _size(text: str, fs: int) -> tuple[float, float]:
    lines = text.split("\n")
    return max(len(s) for s in lines) * fs * 0.6, len(lines) * fs * 1.25


def text(eid: str, x: float, y: float, s: str, fs: int = 16, color: str = BODY,
         container: str | None = None, align: str = "left") -> dict:
    w, h = _size(s, fs)
    e = _base("text", eid, x, y, w, h)
    e.update({
        "text": s, "originalText": s, "fontSize": fs, "fontFamily": 3,
        "textAlign": align, "verticalAlign": "middle" if container else "top",
        "strokeColor": color, "strokeWidth": 1, "containerId": container,
        "lineHeight": 1.25,
    })
    return e


def shape(eid: str, x: float, y: float, w: float, h: float, label: str, kind: str,
          form: str = "rectangle", fs: int = 16, dashed: bool = False) -> dict:
    fill, stroke = C[kind]
    e = _base(form, eid, x, y, w, h)
    e.update({"strokeColor": stroke, "backgroundColor": fill})
    if form == "rectangle":
        e["roundness"] = {"type": 3}
    if dashed:
        e["strokeStyle"] = "dashed"
    tw, th = _size(label, fs)
    color = "#ffffff" if kind == "hero" else ONLIGHT
    text(f"{eid}_t", x + (w - tw) / 2, y + (h - th) / 2, label, fs, color, eid, "center")
    e["boundElements"] = [{"id": f"{eid}_t", "type": "text"}]
    return e


def arrow(eid: str, src: str, dst: str, side: str = "h", color: str | None = None,
          dashed: bool = False) -> None:
    a, b = by_id[src], by_id[dst]
    if side == "h":
        x1, y1 = a["x"] + a["width"], a["y"] + a["height"] / 2
        x2, y2 = b["x"], b["y"] + b["height"] / 2
    else:
        x1, y1 = a["x"] + a["width"] / 2, a["y"] + a["height"]
        x2, y2 = b["x"] + b["width"] / 2, b["y"]
    e = _base("arrow", eid, x1, y1, abs(x2 - x1), abs(y2 - y1))
    e.update({
        "strokeColor": color or a["strokeColor"], "points": [[0, 0], [x2 - x1, y2 - y1]],
        "startBinding": {"elementId": src, "focus": 0, "gap": 4},
        "endBinding": {"elementId": dst, "focus": 0, "gap": 4},
        "startArrowhead": None, "endArrowhead": "arrow",
    })
    if dashed:
        e["strokeStyle"] = "dashed"
    for end in (a, b):
        end["boundElements"] = (end["boundElements"] or []) + [{"id": eid, "type": "arrow"}]


def flag(eid: str, x: float, y: float, n: int) -> None:
    shape(eid, x, y, 34, 34, str(n), "error", "ellipse", fs=16)


# Title
text("title", 40, 20, "Lockin AI: how it works today", 32, TITLE)
text("subtitle", 40, 66, "As of Oct 8, 2026. Red numbers = known problems (list on the right).",
     18, BODY)

# 1. You
text("h1", 40, 130, "1. YOU", 22, TITLE)
ins = [
    ("in_cc", "Type in\n#control-center"),
    ("in_cd", "/cd  /cdnew  /new\n+ launcher buttons"),
    ("in_reply", "Reply in a\nsession thread"),
    ("in_voice", "Talk\n(Jester voice)"),
    ("in_file", "Attach files\nor images"),
]
for i, (eid, label) in enumerate(ins):
    shape(eid, 40, 180 + i * 120, 230, 90, label, "start", "ellipse", fs=15)
flag("f1", 250, 290, 1)

# 2. EBI bot
text("h2", 380, 130, "2. EBI BOT (Discord)", 22, TITLE)
shape("router", 380, 330, 270, 110, "Message router\nclaude_chat.py", "hero", fs=17)
for eid, _ in ins:
    arrow(f"a_{eid}", eid, "router")
shape("engine", 380, 520, 270, 130,
      "Turn engine\n_run_helper.py\nqueue · max 10 at once\n+ adds lounge notes", "process", fs=14)
arrow("a_router_engine", "router", "engine", "v")
shape("pick", 720, 520, 180, 130, "Which\nengine?", "decision", "diamond", fs=16)
arrow("a_engine_pick", "engine", "pick")
text("note_router", 380, 450, "new thread, folder session\nor quick chat?", 14, BODY)

# 3. AI workers
text("h3", 960, 130, "3. AI WORKERS", 22, TITLE)
workers = [
    ("w_codex", "Codex CLI\n(main brain)"),
    ("w_claude", "Claude Code CLI\n(backup brain)"),
    ("w_dsh", "DeepSeek / GLM\n(DSH, ~380 MB each)"),
    ("w_local", "Ollama\n(local)"),
]
for i, (eid, label) in enumerate(workers):
    shape(eid, 960, 300 + i * 120, 250, 90, label, "ai", fs=15)
    arrow(f"a_{eid}", "pick", eid, color="#b45309")
text("note_workers", 960, 790, "each runs as its own program\nin your project folder", 14, BODY)

# 4. Back to you
text("h4", 1310, 130, "4. BACK TO YOU", 22, TITLE)
outs = [
    ("o_stream", "Live reply\n+ tool cards"),
    ("o_files", "Files\n(only if you say\n'send me')"),
    ("o_ask", "Question\nbuttons"),
    ("o_close", "Close = thread\narchived"),
]
for i, (eid, label) in enumerate(outs):
    shape(eid, 1310, 300 + i * 120, 220, 95, label, "end", "ellipse", fs=14)
    arrow(f"a_{eid}", "w_claude" if i else "w_codex", eid, color="#6d28d9")
flag("f2", 1515, 420, 2)
flag("f7", 1515, 660, 7)

# Behind the scenes
text("h5", 40, 870, "BEHIND THE SCENES", 22, TITLE)
shape("db", 40, 920, 300, 110, "Memory: sessions.db\nthread = session\n+ notifications/tasks db",
      "store", fs=14)
shape("api", 380, 920, 300, 110, "Control API :9876\nlounge · claims · close\nspawn · projects",
      "store", fs=14)
shape("keep", 720, 920, 300, 110, "Keep-alive\nsystemd + health check\n+ Windows task", "store",
      fs=14)
shape("proj", 1060, 920, 300, 110, "Project finders\nlauncher scanner AND\ncatalog (two of them)",
      "store", fs=14)
arrow("a_engine_db", "engine", "db", "v", color="#1e3a5f", dashed=True)
arrow("a_workers_api", "w_local", "api", "v", color="#6d28d9", dashed=True)
flag("f4", 1000, 905, 4)
flag("f3", 1340, 905, 3)

text("h6", 40, 1080, "BOLTED-ON EXTRAS", 22, TITLE)
extras = ["Go Work", "Feature workflow\n(2 copies)", "Teams relay", "Scheduler",
          "13 handoff\nmodules", "Voice x3\ncodebases"]
for i, label in enumerate(extras):
    shape(f"x{i}", 40 + i * 225, 1130, 205, 80, label, "extra", fs=14, dashed=True)
flag("f6", 1380, 1120, 6)
flag("f5", 640, 330, 5)

# Problems legend
text("h7", 1620, 130, "KNOWN PROBLEMS", 22, "#b91c1c")
problems = [
    "Too many ways in: 3 start commands,\n4 ways to resume, ~40 menu commands",
    "Files only arrive if you use\nthe right words",
    "Two project finders: work can\nland in the wrong folder",
    "WSL keep-alive dies on reboot,\nsleep or shutdown",
    "Rate-limit warnings (216) when\nadding you to threads",
    "Feature sprawl: ~79k lines; extras\nnobody uses daily; plans in 5 places",
    "Discord 7-day auto-archive\nsilently closes sessions",
]
for i, p in enumerate(problems):
    y = 185 + i * 95
    flag(f"lg{i}", 1620, y, i + 1)
    text(f"lgt{i}", 1670, y - 2, p, 15, ONLIGHT)

doc = {
    "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
    "elements": els, "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
    "files": {},
}
out = Path(__file__).with_name("lockin-today.excalidraw")
out.write_text(json.dumps(doc, indent=1))
print(f"wrote {out} ({len(els)} elements)")

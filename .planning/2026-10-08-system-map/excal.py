"""Tiny helpers for writing .excalidraw files: shapes, text, labelled arrows, lines."""

from __future__ import annotations

import json
from pathlib import Path

C = {
    "you": ("#fed7aa", "#c2410c"),
    "see": ("#a7f3d0", "#047857"),
    "bot": ("#93c5fd", "#1e3a5f"),
    "ai": ("#ddd6fe", "#6d28d9"),
    "support": ("#dbeafe", "#1e40af"),
    "decision": ("#fef3c7", "#b45309"),
    "error": ("#fecaca", "#b91c1c"),
    "note": ("#f1f5f9", "#64748b"),
}
TITLE, SUB, BODY, ONLIGHT, RED = "#1e40af", "#3b82f6", "#64748b", "#374151", "#b91c1c"


class Canvas:
    def __init__(self) -> None:
        self.els: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.seed = 1000

    def _base(self, kind: str, eid: str, x: float, y: float, w: float, h: float) -> dict:
        self.seed += 1
        e = {
            "type": kind, "id": eid, "x": x, "y": y, "width": w, "height": h,
            "strokeColor": "#1e3a5f", "backgroundColor": "transparent", "fillStyle": "solid",
            "strokeWidth": 2, "strokeStyle": "solid", "roughness": 0, "opacity": 100,
            "angle": 0, "seed": self.seed, "version": 1, "versionNonce": self.seed * 7,
            "isDeleted": False, "groupIds": [], "boundElements": None, "link": None,
            "locked": False,
        }
        self.els.append(e)
        self.by_id[eid] = e
        return e

    @staticmethod
    def size(s: str, fs: int) -> tuple[float, float]:
        lines = s.split("\n")
        return max(len(line) for line in lines) * fs * 0.6, len(lines) * fs * 1.25

    def text(self, eid: str, x: float, y: float, s: str, fs: int = 16, color: str = BODY,
             container: str | None = None, align: str = "left") -> dict:
        w, h = self.size(s, fs)
        e = self._base("text", eid, x, y, w, h)
        e.update({
            "text": s, "originalText": s, "fontSize": fs, "fontFamily": 3,
            "textAlign": align, "verticalAlign": "middle" if container else "top",
            "strokeColor": color, "strokeWidth": 1, "containerId": container,
            "lineHeight": 1.25,
        })
        return e

    def shape(self, eid: str, x: float, y: float, w: float, h: float, label: str, kind: str,
              form: str = "rectangle", fs: int = 15, dashed: bool = False) -> dict:
        fill, stroke = C[kind]
        e = self._base(form, eid, x, y, w, h)
        e.update({"strokeColor": stroke, "backgroundColor": fill})
        if form == "rectangle":
            e["roundness"] = {"type": 3}
        if dashed:
            e["strokeStyle"] = "dashed"
        if label:
            tw, th = self.size(label, fs)
            self.text(f"{eid}_t", x + (w - tw) / 2, y + (h - th) / 2, label, fs, ONLIGHT, eid,
                      "center")
            e["boundElements"] = [{"id": f"{eid}_t", "type": "text"}]
        return e

    def anchor(self, eid: str, side: str) -> tuple[float, float]:
        e = self.by_id[eid]
        x, y, w, h = e["x"], e["y"], e["width"], e["height"]
        return {
            "r": (x + w, y + h / 2), "l": (x, y + h / 2),
            "t": (x + w / 2, y), "b": (x + w / 2, y + h),
        }[side]

    def arrow(self, eid: str, src: str, dst: str, sides: str = "rl",
              via: list[tuple[float, float]] | None = None, label: str = "",
              color: str | None = None, dashed: bool = False, lx: float = 8,
              ly: float = -22) -> None:
        (x1, y1), (x2, y2) = self.anchor(src, sides[0]), self.anchor(dst, sides[1])
        pts = [(x1, y1), *(via or []), (x2, y2)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        e = self._base("arrow", eid, x1, y1, max(xs) - min(xs), max(ys) - min(ys))
        e.update({
            "strokeColor": color or self.by_id[src]["strokeColor"],
            "points": [[px - x1, py - y1] for px, py in pts],
            "startBinding": {"elementId": src, "focus": 0, "gap": 4},
            "endBinding": {"elementId": dst, "focus": 0, "gap": 4},
            "startArrowhead": None, "endArrowhead": "arrow",
        })
        if dashed:
            e["strokeStyle"] = "dashed"
        for end in (self.by_id[src], self.by_id[dst]):
            end["boundElements"] = (end["boundElements"] or []) + [{"id": eid, "type": "arrow"}]
        if label:
            mid = len(pts) // 2
            (ax, ay), (bx, by) = pts[mid - 1], pts[mid]
            self.text(f"{eid}_l", (ax + bx) / 2 + lx, (ay + by) / 2 + ly, label, 13, ONLIGHT)

    def line(self, eid: str, x: float, y: float, w: float, color: str = "#1e3a5f",
             dashed: bool = False, width: int = 2) -> None:
        e = self._base("line", eid, x, y, w, 0)
        e.update({"strokeColor": color, "points": [[0, 0], [w, 0]], "strokeWidth": width})
        if dashed:
            e["strokeStyle"] = "dashed"

    def flag(self, eid: str, x: float, y: float, n: int | str) -> None:
        self.shape(eid, x, y, 34, 34, str(n), "error", "ellipse", fs=15)

    def save(self, path: Path) -> None:
        doc = {
            "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
            "elements": self.els,
            "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {},
        }
        path.write_text(json.dumps(doc, indent=1))
        print(f"wrote {path} ({len(self.els)} elements)")

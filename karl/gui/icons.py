from __future__ import annotations

import tkinter as tk
from typing import Optional

from ..theme import ACCENT, DANGER, INFO, MUTED, SUCCESS
from ..ui import px

WHITE = "#ffffff"
GOLD = "#f2c230"
PAPER = "#f3e7a8"
INK = "#6b5d2a"
SHEET = "#e8e4de"
GRID = 16

SHAPES = {
    "toggle": [("rect", 1, 1, 15, 15, SUCCESS),
               ("poly", (3, 8, 6.5, 12, 13.5, 5, 12, 3.5, 6.5, 9, 4.5, 6.5), WHITE)],
    "favorite": [("poly", (8, 0.8, 9.94, 5.63, 15.13, 5.98, 11.14, 9.32, 12.41, 14.37, 8, 11.6,
                           3.59, 14.37, 4.86, 9.32, 0.87, 5.98, 6.06, 5.63), GOLD)],
    "position": [("poly", (4.5, 1, 0.5, 6, 3.5, 6, 3.5, 15, 5.5, 15, 5.5, 6, 8.5, 6), SUCCESS),
                 ("poly", (11.5, 15, 7.5, 10, 10.5, 10, 10.5, 1, 12.5, 1, 12.5, 10, 15.5, 10),
                  DANGER)],
    "details": [("oval", 1, 1, 15, 15, INFO), ("rect", 7, 3.5, 9, 5.5, WHITE),
                ("rect", 7, 7, 9, 12.5, WHITE)],
    "web": [("oval", 1, 1, 15, 15, INFO), ("oval", 2.5, 2.5, 13.5, 13.5, None),
            ("oval", 4.5, 1, 11.5, 15, INFO), ("oval", 6, 2.5, 10, 13.5, None),
            ("rect", 1.5, 7.2, 14.5, 8.8, INFO)],
    "rollback": [("poly", (1, 8, 7, 2, 7, 6, 15, 6, 15, 10, 7, 10, 7, 14), ACCENT)],
    "versions": [("rect", 5, 1, 15, 10, MUTED), ("rect", 1, 5, 11, 15, INFO),
                 ("rect", 3, 8, 9, 9.2, WHITE), ("rect", 3, 11, 7, 12.2, WHITE)],
    "note": [("rect", 2, 1, 14, 15, PAPER), ("rect", 4, 4, 12, 5.2, INK),
             ("rect", 4, 7, 12, 8.2, INK), ("rect", 4, 10, 9, 11.2, INK)],
    "tags": [("poly", (1, 1, 8, 1, 15, 8, 8, 15, 1, 8), ACCENT), ("oval", 3, 3, 6, 6, None)],
    "new": [("rect", 6.5, 2, 9.5, 14, SUCCESS), ("rect", 2, 6.5, 14, 9.5, SUCCESS)],
    "copy": [("rect", 5, 1, 15, 11, MUTED), ("rect", 1, 5, 11, 15, SHEET),
             ("rect", 3, 8, 9, 9.2, MUTED), ("rect", 3, 11, 7, 12.2, MUTED)],
    "rename": [("poly", (11, 1.5, 14.5, 5, 6.5, 13, 3, 9.5), GOLD),
               ("poly", (3, 9.5, 6.5, 13, 1.5, 14.5), INK)],
    "export": [("rect", 2, 11.5, 14, 14.5, INFO),
               ("poly", (8, 1, 3, 6, 6.5, 6, 6.5, 10, 9.5, 10, 9.5, 6, 13, 6), SUCCESS)],
    "import": [("rect", 2, 11.5, 14, 14.5, INFO),
               ("poly", (8, 10, 3, 5, 6.5, 5, 6.5, 1, 9.5, 1, 9.5, 5, 13, 5), ACCENT)],
    "list": [("rect", 2, 1, 14, 15, SHEET), ("rect", 4, 3.5, 5.5, 5, INFO),
             ("rect", 7, 3.5, 12, 5, MUTED), ("rect", 4, 7.2, 5.5, 8.7, INFO),
             ("rect", 7, 7.2, 12, 8.7, MUTED), ("rect", 4, 11, 5.5, 12.5, INFO),
             ("rect", 7, 11, 12, 12.5, MUTED)],
    "refresh": [("oval", 1.5, 1.5, 14.5, 14.5, SUCCESS), ("oval", 4.5, 4.5, 11.5, 11.5, None),
                ("rect", 8, 0, 16, 6.5, None), ("rect", 0, 9.5, 8, 16, None),
                ("poly", (8, 0.3, 12.5, 3, 8, 5.7), SUCCESS),
                ("poly", (8, 10.3, 3.5, 13, 8, 15.7), SUCCESS)],
    "save": [("rect", 1, 1, 15, 15, INFO), ("rect", 4, 1, 12, 6, SHEET),
             ("rect", 9, 2, 11, 5, INFO), ("rect", 3.5, 9, 12.5, 15, SHEET),
             ("rect", 5, 10.5, 11, 11.5, MUTED), ("rect", 5, 12.5, 11, 13.5, MUTED)],
    "clock": [("oval", 1, 1, 15, 15, INFO), ("oval", 2.7, 2.7, 13.3, 13.3, SHEET),
              ("rect", 7.2, 4, 8.8, 8.8, INK), ("rect", 7.2, 7.2, 11.5, 8.8, INK)],
    "remove": [("poly", (2, 4, 4, 2, 14, 12, 12, 14), DANGER),
               ("poly", (12, 2, 14, 4, 4, 14, 2, 12), DANGER)],
}
_cache: dict[tuple, object] = {}


def _inside(shape, x: float, y: float) -> bool:
    if shape[0] == "rect":
        return shape[1] <= x < shape[3] and shape[2] <= y < shape[4]
    if shape[0] == "oval":
        rx, ry = (shape[3] - shape[1]) / 2, (shape[4] - shape[2]) / 2
        return ((x - shape[1] - rx) / rx) ** 2 + ((y - shape[2] - ry) / ry) ** 2 <= 1
    pts, hit = shape[1], False
    n = len(pts) // 2
    for i in range(n):
        x1, y1 = pts[2 * i], pts[2 * i + 1]
        x2, y2 = pts[2 * ((i + 1) % n)], pts[2 * ((i + 1) % n) + 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def pixels(kind: str, size: int) -> list[list[Optional[str]]]:
    step = GRID / size
    rows = []
    for j in range(size):
        row: list[Optional[str]] = []
        for i in range(size):
            color = None
            for shape in SHAPES[kind]:
                if _inside(shape, (i + 0.5) * step, (j + 0.5) * step):
                    color = shape[-1]
            row.append(color)
        rows.append(row)
    return rows


def image(kind: str, master=None):
    size = px(GRID)
    key = (kind, size)
    if key not in _cache:
        try:
            img = tk.PhotoImage(master=master, width=size, height=size)
        except tk.TclError:
            return None
        for y, row in enumerate(pixels(kind, size)):
            start = 0
            for x in range(1, size + 1):
                if x == size or row[x] != row[start]:
                    if row[start]:
                        img.put(row[start], to=(start, y, x, y + 1))
                    start = x
        _cache[key] = img
    return _cache[key]

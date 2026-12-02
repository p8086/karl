from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..theme import ACCENT, ACCENT_HOVER, BORDER, DANGER, FG, FONT, INFO, MUTED, PANEL, SUCCESS
from ..ui import px

SEGMENTS = ("mods",)
VERSION_COLORS = {"latest": SUCCESS, "old": DANGER, "unknown": MUTED}


def draw_icon(c: tk.Canvas, kind: str, color: str = MUTED) -> None:
    u = px(14) / 14
    c.delete("all")
    if kind == "mods":
        c.create_rectangle(1 * u, 5 * u, 9 * u, 13 * u, fill=ACCENT, outline="")
        c.create_rectangle(5 * u, 1 * u, 13 * u, 9 * u, fill=ACCENT_HOVER, outline=PANEL)
    elif kind == "info":
        c.create_oval(1 * u, 1 * u, 13 * u, 13 * u, fill=INFO, outline="")
        c.create_rectangle(6 * u, 3 * u, 8 * u, 5 * u, fill="#ffffff", outline="")
        c.create_rectangle(6 * u, 6 * u, 8 * u, 11 * u, fill="#ffffff", outline="")
    elif kind == "dot":
        c.create_oval(2 * u, 2 * u, 12 * u, 12 * u, fill=color, outline="")
    else:
        c.create_oval(1 * u, 1 * u, 13 * u, 13 * u, outline=color, width=max(1, int(u)))
        c.create_oval(5 * u, 1 * u, 9 * u, 13 * u, outline=color, width=max(1, int(u)))
        c.create_line(1 * u, 7 * u, 13 * u, 7 * u, fill=color, width=max(1, int(u)))


class StatusBar(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=PANEL)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self.row = row = tk.Frame(self, bg=PANEL, padx=px(10))
        row.pack(fill="x")
        self.items: dict[str, tuple[tk.Canvas, tk.Label]] = {}
        self.progress = ttk.Progressbar(row, mode="determinate", length=px(140))
        self.progress.pack(side="right", pady=px(5))
        self.separator()
        self.update = tk.Label(row, text="⟳", bg=PANEL, fg=MUTED, font=(FONT, 11),
                               cursor="hand2")
        self.update_dot = self.icon(row, "dot")
        self.update_sep = tk.Frame(row, bg=BORDER, width=1)
        self.version_state = "unknown"
        self.github = self.link("GitHub ↗")
        self.github_icon = self.icon(row, "globe", INFO)
        self.github_icon.pack(side="right", padx=(0, px(5)))
        self.separator()
        self.console = self.link("")
        self.console_icon = self.icon(row, "info")
        self.console_icon.configure(cursor="hand2")
        self.console_icon.pack(side="right", padx=(0, px(5)))
        for kind in SEGMENTS:
            self.separator()
            self.segment(kind)
        self.separator()
        tk.Label(row, textvariable=app.status, bg=PANEL, fg=MUTED, font=(FONT, 9),
                 anchor="w").pack(side="left", fill="x", expand=True)

    @staticmethod
    def icon(parent, kind: str, color: str = MUTED) -> tk.Canvas:
        c = tk.Canvas(parent, width=px(14), height=px(14), bg=PANEL, highlightthickness=0, bd=0)
        draw_icon(c, kind, color)
        return c

    def separator(self) -> None:
        tk.Frame(self.row, bg=BORDER, width=1).pack(side="right", fill="y", padx=px(8),
                                                    pady=px(4))

    def link(self, text: str) -> tk.Label:
        b = tk.Label(self.row, text=text, bg=PANEL, fg=MUTED, font=(FONT, 9), cursor="hand2")
        b.pack(side="right")
        b.bind("<Enter>", lambda _e: b.configure(fg=FG))
        b.bind("<Leave>", lambda _e: b.configure(fg=MUTED))
        return b

    def segment(self, kind: str) -> None:
        box = tk.Frame(self.row, bg=PANEL)
        box.pack(side="right")
        icon = self.icon(box, kind)
        icon.pack(side="left")
        label = tk.Label(box, bg=PANEL, fg=FG, font=(FONT, 9))
        label.pack(side="left", padx=(px(5), 0))
        self.items[kind] = (icon, label)

    def set(self, kind: str, text: str) -> None:
        self.items[kind][1].configure(text=text)

    def show_update(self, shown: bool) -> None:
        if shown:
            self.update.pack(side="right", before=self.github)
            self.update_dot.pack(side="right", padx=(0, px(5)), before=self.github)
            self.update_sep.pack(side="right", fill="y", padx=px(8), pady=px(4),
                                 before=self.github)
        else:
            for w in (self.update, self.update_dot, self.update_sep):
                w.pack_forget()

    def set_version(self, state: str) -> None:
        self.version_state = state
        draw_icon(self.update_dot, "dot", VERSION_COLORS[state])

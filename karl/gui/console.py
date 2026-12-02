from __future__ import annotations

import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk
from typing import Optional

from .. import APP_TITLE, VERSION, gamelog
from ..crash import LOG_NAME
from ..i18n import human_size, tr
from ..theme import ACCENT, BG, BORDER, DANGER, FG, FONT, INFO, MUTED, PANEL
from ..ui import px
from .common import open_path

TABS = ("log", "game", "versions")
CACHE_SECONDS = 300
MAX_LINES = 1000
ROWS = 7
HEIGHT = 150
WATCH_MS = 2000


def tab_icon(parent, kind: str) -> tk.Canvas:
    size = px(16)
    u = size / 16
    c = tk.Canvas(parent, width=size, height=size, bg=PANEL, highlightthickness=0, bd=0,
                  cursor="hand2")
    if kind == "log":
        c.create_oval(1 * u, 1 * u, 15 * u, 15 * u, fill=INFO, outline="")
        c.create_rectangle(7 * u, 4 * u, 9 * u, 6 * u, fill="#ffffff", outline="")
        c.create_rectangle(7 * u, 7 * u, 9 * u, 12 * u, fill="#ffffff", outline="")
    elif kind == "versions":
        c.create_rectangle(5 * u, 1 * u, 15 * u, 10 * u, fill=MUTED, outline="")
        c.create_rectangle(1 * u, 5 * u, 11 * u, 15 * u, fill=INFO, outline="")
        c.create_rectangle(3 * u, 8 * u, 9 * u, 9 * u, fill="#ffffff", outline="")
        c.create_rectangle(3 * u, 11 * u, 7 * u, 12 * u, fill="#ffffff", outline="")
    else:
        c.create_rectangle(3 * u, 1 * u, 13 * u, 15 * u, fill=FG, outline="")
        c.create_rectangle(3 * u, 1 * u, 13 * u, 3 * u, fill=DANGER, outline="")
        for y in (5, 8, 11):
            c.create_rectangle(5 * u, y * u, 11 * u, (y + 1) * u, fill=BORDER, outline="")
    return c


class Console(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        view = app.config_.view
        self.current = view.get("console_tab") if view.get("console_tab") in TABS else "log"
        self.visible = False
        self.lines: list[tuple[str, str, str]] = []
        self.tabs: dict[str, tuple] = {}
        self.tools: dict[str, tk.Frame] = {}
        self.game_path: Optional[Path] = None
        self.game_stamp: tuple = ()
        self.session_paths: dict[str, Path] = {}
        self.loading = False
        self.pending = False
        self.ver_mod: Optional[int] = None
        self.ver_cache: dict[tuple, tuple] = {}
        self._ver_job = None

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        strip = tk.Frame(self, bg=BG, padx=16)
        strip.pack(fill="x", pady=(px(6), 0))
        for key in TABS:
            self._tab(strip, key)
        self._log_tools(strip)
        self._game_tools(strip)
        self._versions_tools(strip)
        self.body = tk.Frame(self, bg=BG, height=px(HEIGHT))
        self.body.pack(fill="x", padx=16)
        self.body.pack_propagate(False)
        self._versions_body()

        self.box = box = tk.Frame(self.body, bg=BORDER, padx=1, pady=1)
        self.text = tk.Text(box, height=ROWS, wrap="word", bg=PANEL, fg=FG, relief="flat", bd=0,
                            padx=8, pady=6, font=(FONT, 9), insertbackground=FG,
                            highlightthickness=0, cursor="arrow")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.text.yview)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.configure(yscrollcommand=sb.set, state="disabled")
        self.text.tag_configure("time", foreground=MUTED)
        self.text.tag_configure("muted", foreground=MUTED)
        self.text.tag_configure("warn", foreground=ACCENT)
        self.text.tag_configure("error", foreground=DANGER)
        self.text.tag_configure("mod", foreground=INFO, font=(FONT, 9, "bold"))

        self.add(f"{APP_TITLE} {VERSION}")
        self._paint()
        self._watch()

    def _tab(self, strip, key: str) -> None:
        edge = tk.Frame(strip, bg=BORDER)
        edge.pack(side="left", anchor="s", padx=(0, 2))
        inner = tk.Frame(edge, bg=PANEL, padx=px(8), pady=px(4), cursor="hand2")
        inner.pack(padx=1, pady=(1, 0))
        icon = tab_icon(inner, key)
        icon.pack(side="left")
        label = tk.Label(inner, text=tr(f"console.tab_{key}"), bg=PANEL, fg=FG, font=(FONT, 9),
                         cursor="hand2")
        label.pack(side="left", padx=(px(5), 0))
        for w in (inner, icon, label):
            w.bind("<Button-1>", lambda _e, k=key: self.select(k))
        self.tabs[key] = (edge, inner, icon, label)

    def _link(self, parent, text: str, command) -> tk.Label:
        b = tk.Label(parent, text=text, bg=BG, fg=MUTED, font=(FONT, 9), cursor="hand2")
        b.bind("<Button-1>", lambda _e: command())
        b.bind("<Enter>", lambda _e: b.configure(fg=FG))
        b.bind("<Leave>", lambda _e: b.configure(fg=MUTED))
        b.pack(side="right", padx=(px(12), 0))
        return b

    def _log_tools(self, strip) -> None:
        bar = self.tools["log"] = tk.Frame(strip, bg=BG)
        self._link(bar, tr("mine.clear"), self.clear)
        self._link(bar, tr("diag.copy"), self.copy)

    def _game_tools(self, strip) -> None:
        bar = self.tools["game"] = tk.Frame(strip, bg=BG)
        self._link(bar, tr("console.open"), self.open_file)
        self._link(bar, tr("diag.copy"), self.copy)
        self.search = tk.StringVar()
        ttk.Entry(bar, textvariable=self.search, width=18).pack(side="right", padx=(px(4), 0))
        tk.Label(bar, text="⌕", bg=BG, fg=MUTED, font=(FONT, 11)).pack(side="right",
                                                                       padx=(px(10), 0))
        self.search.trace_add("write", lambda *_a: self._search_changed())
        self._search_job = None
        self.filter_labels = {tr(f"gamelog.filter_{k}"): k for k in gamelog.FILTERS}
        saved = self.app.config_.view.get("gamelog_filter")
        mode = saved if saved in gamelog.FILTERS else gamelog.FILTERS[0]
        self.filter = tk.StringVar(value=tr(f"gamelog.filter_{mode}"))
        combo = ttk.Combobox(bar, textvariable=self.filter, state="readonly", width=12,
                             values=list(self.filter_labels))
        combo.pack(side="right", padx=(px(8), 0))
        combo.bind("<<ComboboxSelected>>", lambda _e: self._filter_changed())
        self.session = tk.StringVar()
        self.session_combo = ttk.Combobox(bar, textvariable=self.session, state="readonly",
                                          width=20)
        self.session_combo.pack(side="right")
        self.session_combo.bind("<<ComboboxSelected>>", lambda _e: self.reload_game())

    def _versions_tools(self, strip) -> None:
        bar = self.tools["versions"] = tk.Frame(strip, bg=BG)
        self._link(bar, tr("versions.install"), self.install_version)
        self.ver_name = tk.Label(bar, bg=BG, fg=FG, font=(FONT, 9, "bold"))
        self.ver_name.pack(side="right")

    def _versions_body(self) -> None:
        self.ver_box = box = tk.Frame(self.body, bg=BORDER, padx=1, pady=1)
        inner = tk.Frame(box, bg=PANEL)
        inner.pack(fill="both", expand=True)
        self.ver_msg = tk.Label(inner, bg=PANEL, fg=MUTED, font=(FONT, 9), anchor="w",
                                padx=8, pady=6)
        cols = ("version", "date", "size", "state")
        self.ver_tree = ttk.Treeview(inner, columns=cols, show="headings", height=ROWS - 2,
                                     selectmode="browse")
        for c, w in zip(cols, (260, 140, 110, 110)):
            self.ver_tree.heading(c, text=tr(f"versions.col_{c}"))
            self.ver_tree.column(c, width=px(w), anchor="w")
        sb = ttk.Scrollbar(inner, orient="vertical", command=self.ver_tree.yview)
        sb.pack(side="right", fill="y")
        self.ver_tree.pack(side="left", fill="both", expand=True)
        self.ver_tree.configure(yscrollcommand=sb.set)
        self.ver_tree.bind("<Double-1>", lambda _e: self.install_version())

    def _paint(self) -> None:
        versions = self.current == "versions"
        for box, on in ((self.box, not versions), (self.ver_box, versions)):
            if on:
                box.pack(fill="both", expand=True)
            else:
                box.pack_forget()
        for key, (edge, inner, icon, label) in self.tabs.items():
            on = key == self.current
            bg = PANEL if on else BG
            edge.configure(bg=BORDER if on else BG)
            inner.configure(bg=bg)
            icon.configure(bg=bg)
            label.configure(bg=bg, fg=FG if on else MUTED)
        for key, bar in self.tools.items():
            if key == self.current:
                bar.pack(side="right")
            else:
                bar.pack_forget()

    def select(self, key: str) -> None:
        if key not in TABS or key == self.current:
            return
        self.current = key
        self.app.config_.view = dict(self.app.config_.view, console_tab=key)
        self.app.config_.save()
        self._paint()
        self.show()

    def show(self) -> None:
        if self.current == "log":
            self._render_log()
        elif self.current == "versions":
            self.load_versions()
        else:
            self._write([], clear=True)
            self.reload_game()

    def show_versions(self, mod_id: Optional[int], switch: bool = False) -> None:
        self.ver_mod = mod_id
        if self._ver_job is not None:
            self.after_cancel(self._ver_job)
            self._ver_job = None
        if switch and self.visible and self.current != "versions":
            self.select("versions")
        elif self.current == "versions" and self.visible:
            if switch:
                self.load_versions()
            else:
                self._ver_job = self.after(250, self.load_versions)

    def _versions_message(self, text: str) -> None:
        self.ver_tree.delete(*self.ver_tree.get_children())
        self.ver_msg.configure(text=text)
        self.ver_msg.pack(side="top", fill="x", before=self.ver_tree)

    def load_versions(self) -> None:
        self._ver_job = None
        lib, mid = self.app.lib, self.ver_mod
        e = lib.mods.get(mid) if mid is not None else None
        if e is None:
            self.ver_name.configure(text="")
            self._versions_message(tr("console.versions_hint"))
            return
        self.ver_name.configure(text=e.name)
        key = (mid, e.file_id)
        cached = self.ver_cache.get(key)
        if cached and time.time() - cached[0] < CACHE_SECONDS:
            self._versions_fill(cached[1])
            return
        self._versions_message(tr("versions.loading"))

        def done(versions):
            self.ver_cache[key] = (time.time(), versions)
            if self.ver_mod == mid and self.winfo_exists():
                self._versions_fill(versions)

        def fail(err):
            if self.ver_mod == mid and self.winfo_exists():
                self._versions_message(str(err))

        self.app.submit(lambda: lib.available_versions(mid), done, fail)

    def _versions_fill(self, versions: list[dict]) -> None:
        tree = self.ver_tree
        self.ver_msg.pack_forget()
        tree.delete(*tree.get_children())
        for v in versions:
            when = time.strftime("%d/%m/%Y", time.localtime(v["date"])) if v["date"] else "-"
            tree.insert("", "end", iid=str(v["file_id"]),
                        values=(v["version"], when, human_size(v["size"]),
                                tr("versions.current") if v["current"] else ""))
        current = next((v for v in versions if v["current"]), None)
        tree.selection_set([str(current["file_id"])] if current else [])

    def install_version(self) -> None:
        sel = self.ver_tree.selection()
        e = self.app.lib.mods.get(self.ver_mod) if self.ver_mod is not None else None
        if not sel or e is None or self.app.busy or int(sel[0]) == e.file_id:
            return
        self.app.mine._install_version(self.ver_mod, int(sel[0]))

    def _write(self, chunks, clear: bool = False, follow: bool = True) -> None:
        t = self.text
        t.configure(state="normal")
        if clear:
            t.delete("1.0", "end")
        for text, tag in chunks:
            t.insert("end", text, (tag,) if tag else ())
        t.configure(state="disabled")
        if follow:
            t.see("end")

    @staticmethod
    def _log_chunks(row) -> list[tuple[str, str]]:
        when, msg, level = row
        return [(when + "  ", "time"), (msg + "\n", level)]

    def _render_log(self) -> None:
        self._write([c for row in self.lines for c in self._log_chunks(row)], clear=True)

    def add(self, msg, level: str = "") -> None:
        msg = " ".join(str(msg).split())
        if not msg or (self.lines and self.lines[-1][1:] == (msg, level)):
            return
        row = (datetime.now().strftime("%H:%M:%S"), msg, level)
        self.lines.append(row)
        trimmed = len(self.lines) > MAX_LINES
        if trimmed:
            del self.lines[:MAX_LINES // 5]
        if self.current != "log":
            return
        if trimmed:
            self._render_log()
        else:
            self._write(self._log_chunks(row))

    def clear(self) -> None:
        self.lines.clear()
        if self.current == "log":
            self._render_log()

    def copy(self) -> None:
        try:
            text = self.text.get("sel.first", "sel.last")
        except tk.TclError:
            text = ""
        if not text.strip():
            text = self.text.get("1.0", "end")
        self.clipboard_clear()
        self.clipboard_append(text.strip() + "\n")
        self.app.status.set(tr("browse.copied"))

    def open_file(self) -> None:
        if self.game_path is not None:
            open_path(self.game_path)

    def mode(self) -> str:
        return self.filter_labels.get(self.filter.get(), gamelog.FILTERS[0])

    def _filter_changed(self) -> None:
        self.app.config_.view = dict(self.app.config_.view, gamelog_filter=self.mode())
        self.app.config_.save()
        self.reload_game()

    def _search_changed(self) -> None:
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(300, self.reload_game)

    def reload_game(self) -> None:
        self._search_job = None
        if self.loading:
            self.pending = True
            return
        self.loading = True
        lib = self.app.lib
        wanted = self.session_paths.get(self.session.get())
        mode, search = self.mode(), self.search.get()

        def work():
            try:
                paks = lib.paks_dir()
            except Exception:
                return None
            files = gamelog.log_files(paks)
            if not files:
                return None
            path = wanted if wanted in files else files[0]
            mark = gamelog.stamp(path)
            try:
                index = gamelog.mod_index(lib, paks)
            except Exception:
                index = None
            rows = gamelog.entries(gamelog.read_lines(path), index, mode, search)
            return files, path, mark, rows

        self.app.submit(work, self._game_loaded, lambda err: self._game_loaded(None))

    @staticmethod
    def _session_label(path: Path) -> str:
        if path.name == LOG_NAME:
            return tr("gamelog.current")
        try:
            return datetime.fromtimestamp(path.stat().st_mtime).strftime("%d/%m/%Y %H:%M:%S")
        except OSError:
            return path.name

    def _game_loaded(self, res) -> None:
        self.loading = False
        if not self.winfo_exists():
            return
        if self.pending:
            self.pending = False
            self.reload_game()
            return
        if res is None:
            self.game_path, self.game_stamp, self.session_paths = None, (), {}
            self.session_combo.configure(values=[])
            self.session.set("")
            if self.current == "game":
                self._write([(tr("gamelog.empty") + "\n", "muted")], clear=True)
            return
        files, path, mark, rows = res
        same = path == self.game_path
        self.game_path, self.game_stamp = path, mark
        self.session_paths = {self._session_label(p): p for p in files}
        self.session_combo.configure(values=list(self.session_paths))
        self.session.set(self._session_label(path))
        if self.current != "game":
            return
        try:
            at_end = self.text.yview()[1] >= 0.999
        except (tk.TclError, TypeError, IndexError):
            at_end = True
        chunks: list[tuple[str, str]] = []
        for e in rows:
            if e["time"]:
                chunks.append((e["time"] + "  ", "time"))
            if e["mod"]:
                chunks.append((f"[{e['mod']}] ", "mod"))
            chunks.append((e["text"], e["level"]))
            if e["count"] > 1:
                chunks.append((f"  ×{e['count']}", "muted"))
            chunks.append(("\n", ""))
        if not chunks:
            chunks = [(tr("gamelog.nothing") + "\n", "muted")]
        self._write(chunks, clear=True, follow=at_end or not same)

    def _watch(self) -> None:
        if not self.winfo_exists():
            return
        try:
            if (self.visible and self.current == "game" and not self.loading
                    and self.game_path is not None
                    and gamelog.stamp(self.game_path) != self.game_stamp):
                self.reload_game()
            self.after(WATCH_MS, self._watch)
        except tk.TclError:
            pass

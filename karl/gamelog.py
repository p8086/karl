from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from . import merge, pakfile
from .crash import CRITICAL, LOG_NAME, fsd_dir

MAX_BYTES = 4 * 1024 * 1024
MAX_BACKUPS = 10
MAX_SHOWN = 3000
FILTERS = ("issues", "mods", "all")
LEVELS = {"Fatal": "error", "Error": "error", "Warning": "warn"}
QUIET = {"LogPakFile", "LogShaderLibrary"}
STAMP = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):\d+\]\[[ \d]*\]")
LINE = re.compile(r"^(\w+): (?:(Fatal|Error|Warning|Display|Verbose|VeryVerbose): )?")
PACKAGE = re.compile(r"/Game/[\w\-./]+")
PAK = re.compile(r"FSD-WindowsNoEditor_karl_[\w\-.]+?_P\.pak", re.I)
CONTENT = re.compile(r"(?:^|/)content/(.+)\.(?:uasset|umap)$")
NUMBERS = re.compile(r"\d+")
_roots_cache: dict[tuple, frozenset] = {}


def logs_dir(paks_dir) -> Path:
    return fsd_dir(paks_dir) / "Saved" / "Logs"


def log_files(paks_dir) -> list[Path]:
    folder = logs_dir(paks_dir)
    current = folder / LOG_NAME
    out = [current] if current.is_file() else []
    backups = []
    try:
        for p in folder.glob("FSD-backup-*.log"):
            backups.append((p.stat().st_mtime, p))
    except OSError:
        pass
    backups.sort(key=lambda t: t[0], reverse=True)
    return out + [p for _, p in backups[:MAX_BACKUPS]]


def stamp(path) -> tuple:
    try:
        st = Path(path).stat()
    except OSError:
        return ()
    return (st.st_mtime, st.st_size)


def read_lines(path) -> list[str]:
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - MAX_BYTES))
            data = f.read()
    except OSError:
        return []
    lines = data.decode("utf-8", errors="replace").lstrip("﻿").splitlines()
    return lines[1:] if size > MAX_BYTES else lines


def game_roots(paks_dir) -> frozenset:
    for name in merge.GAME_PAKS:
        pak = Path(paks_dir) / name
        key = (str(pak),) + stamp(pak)
        if len(key) == 1:
            continue
        if key not in _roots_cache:
            try:
                files = pakfile.list_files(pak)
            except Exception:
                files = []
            roots = set()
            for f in files:
                m = CONTENT.search(f.lower())
                if m and "/" in m.group(1):
                    roots.add(m.group(1).split("/", 1)[0])
            _roots_cache.clear()
            _roots_cache[key] = frozenset(roots)
        return _roots_cache[key]
    return frozenset()


class ModIndex:
    def __init__(self, shared_roots: Iterable[str] = ()):
        self.shared = set(shared_roots)
        self.packages: dict[str, str] = {}
        self.roots: dict[str, Optional[str]] = {}
        self.paks: dict[str, str] = {}

    def add(self, name: str, pak_names: Iterable[str], files: Iterable[str]) -> None:
        for p in pak_names:
            self.paks[Path(p).name.lower()] = name
        for f in files:
            m = CONTENT.search(f.lower())
            if not m:
                continue
            rel = m.group(1)
            self.packages.setdefault("/game/" + rel, name)
            if "/" in rel:
                root = rel.split("/", 1)[0]
                if root not in self.shared:
                    self.roots[root] = name if self.roots.get(root, name) == name else None

    def owner(self, line: str) -> str:
        m = PAK.search(line)
        if m and m.group(0).lower() in self.paks:
            return self.paks[m.group(0).lower()]
        keys = [p.lower().split(".", 1)[0].rstrip("/") for p in PACKAGE.findall(line)]
        for key in keys:
            if key in self.packages:
                return self.packages[key]
        for key in keys:
            parts = key.split("/")
            if len(parts) > 3 and self.roots.get(parts[2]):
                return self.roots[parts[2]]
        return ""


def mod_index(lib, paks_dir) -> ModIndex:
    index = ModIndex(game_roots(paks_dir))
    for e in lib.folder_mods():
        if not e.installed_paks:
            continue
        files: set = set()
        for pak in e.cached_paks:
            files |= lib._pak_contents(pak)
        index.add(e.name, e.installed_paks, files)
    return index


def _clock(m) -> str:
    try:
        utc = datetime(*(int(g) for g in m.groups()), tzinfo=timezone.utc)
        return utc.astimezone().strftime("%H:%M:%S")
    except (ValueError, OSError, OverflowError):
        return ""


def entries(lines: Iterable[str], index: Optional[ModIndex] = None, mode: str = "issues",
            search: str = "") -> list[dict]:
    words = search.lower().split()
    out: list[dict] = []
    seen: dict[tuple, dict] = {}
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        when = ""
        m = STAMP.match(line)
        if m:
            when, line = m, line[m.end():]
        m = LINE.match(line)
        cat = m.group(1) if m else ""
        level = LEVELS.get((m.group(2) if m else "") or "", "")
        if CRITICAL in line:
            level = "error"
        mod = index.owner(line) if index is not None else ""
        if mode == "issues" and not level:
            continue
        if mode == "mods" and not (mod and (level or cat not in QUIET)):
            continue
        if words and not all(w in f"{line} {mod}".lower() for w in words):
            continue
        if mode != "all":
            key = (mod, NUMBERS.sub("#", line))
            if key in seen:
                seen[key]["count"] += 1
                continue
        e = {"time": _clock(when) if when else "", "text": line, "level": level, "mod": mod,
             "count": 1}
        if mode != "all":
            seen[key] = e
        out.append(e)
    return out[-MAX_SHOWN:]

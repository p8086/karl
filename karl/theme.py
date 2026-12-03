import subprocess
import sys

MODES = ("dark", "light")
PALETTES = {
    "dark": {"BG": "#121110", "PANEL": "#1e1c1a", "CARD": "#262321", "BORDER": "#3a3532",
             "CHIP": "#3a3532", "BUTTON": "#33302d", "BUTTON_HOVER": "#403c38", "FG": "#f1ede8",
             "MUTED": "#a39c94", "ACCENT": "#e69a1e", "ACCENT_HOVER": "#f2ad3a",
             "ON_ACCENT": "#1a1714", "DANGER": "#e05a4f", "SUCCESS": "#5fbf6a",
             "INFO": "#6aa9e0", "IMAGE_BG": "#0d0c0b"},
    "light": {"BG": "#f4f1ec", "PANEL": "#ffffff", "CARD": "#ebe7e1", "BORDER": "#c9c2b8",
              "CHIP": "#ddd6cc", "BUTTON": "#e2dcd3", "BUTTON_HOVER": "#d3ccc2", "FG": "#1d1a17",
              "MUTED": "#6b645c", "ACCENT": "#c26e00", "ACCENT_HOVER": "#d98414",
              "ON_ACCENT": "#1a1714", "DANGER": "#c0392b", "SUCCESS": "#2e8b3d",
              "INFO": "#2b77b8", "IMAGE_BG": "#e1dcd4"},
}


def saved_mode() -> str:
    try:
        from .paths import CONFIG_FILE, read_json
        mode = read_json(CONFIG_FILE, {}).get("theme")
    except Exception:
        mode = None
    return mode if mode in MODES else MODES[0]


MODE = saved_mode()
_P = PALETTES[MODE]
BG = _P["BG"]
PANEL = _P["PANEL"]
CARD = _P["CARD"]
BORDER = _P["BORDER"]
CHIP = _P["CHIP"]
BUTTON = _P["BUTTON"]
BUTTON_HOVER = _P["BUTTON_HOVER"]
FG = _P["FG"]
MUTED = _P["MUTED"]
ACCENT = _P["ACCENT"]
ACCENT_HOVER = _P["ACCENT_HOVER"]
ON_ACCENT = _P["ON_ACCENT"]
DANGER = _P["DANGER"]
SUCCESS = _P["SUCCESS"]
INFO = _P["INFO"]
IMAGE_BG = _P["IMAGE_BG"]

if sys.platform == "win32":
    FONT = "Segoe UI"
elif sys.platform == "darwin":
    FONT = "Helvetica Neue"
else:
    def _linux_font() -> str:
        try:
            have = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True,
                                  timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            return "Ubuntu"
        families = {f.strip().lower() for line in have.splitlines() for f in line.split(",")}
        for name in ("Ubuntu", "Noto Sans", "Cantarell", "Inter", "DejaVu Sans", "Liberation Sans"):
            if name.lower() in families:
                return name
        return "TkDefaultFont"

    FONT = _linux_font()

"""FileMorph's log files (%LOCALAPPDATA%\\FileMorph\\logs) and the diagnostic summary users can copy
into a bug report. Logs hold file names and error details only, never file contents, and never
leave the PC unless the user pastes them somewhere."""
from __future__ import annotations

import os
import platform
import sys
import time
from pathlib import Path

MAX_BYTES = 512 * 1024  # each log is trimmed to its newest half once it grows past this


def logs_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".cache")
    d = Path(base) / "FileMorph" / "logs"
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return d


def write(name: str, text: str) -> None:
    """Append a timestamped entry to logs/<name> (best effort, never raises)."""
    try:
        f = logs_dir() / name
        if f.exists() and f.stat().st_size > MAX_BYTES:
            keep = f.read_bytes()[-MAX_BYTES // 2:]
            f.write_bytes(keep[keep.find(b"\n") + 1:])
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {text.rstrip()}\n")
    except OSError:
        pass


def tail(name: str, lines: int = 30) -> str:
    try:
        return "\n".join((logs_dir() / name).read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])
    except OSError:
        return ""


def diagnostics() -> str:
    """A plain-text summary for bug reports: versions, engines found, recent errors."""
    from .. import __version__
    out = [f"FileMorph {__version__} ({'installed' if getattr(sys, 'frozen', False) else 'source'})",
           f"Windows: {platform.platform()}" if sys.platform == "win32" else f"OS: {platform.platform()}",
           f"Python {sys.version.split()[0]}"]
    try:
        from .converters.office import backend_name
        out.append(f"Office backend: {backend_name() or 'none (built-in engines only)'}")
    except Exception as e:  # noqa: BLE001
        out.append(f"Office backend: unknown ({e})")
    try:
        from .converters.media import hw_encoder, tonemap_filter
        out.append(f"Video: GPU encoder {hw_encoder() or 'none'}, HDR tone-mapping {'yes' if tonemap_filter() else 'no'}")
    except Exception as e:  # noqa: BLE001
        out.append(f"Video: unknown ({e})")
    for name in ("errors.log", "crash.log", "updates.log", "install.log"):
        t = tail(name, 25)
        if t:
            out += ["", f"--- {name} (latest) ---", t]
    return "\n".join(out) + "\n"

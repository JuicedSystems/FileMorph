"""Background conversion so the window never freezes."""
from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot

from ..core.engine import convert_file, fallback_dir, merge_to_pdf, parallel_workers
from ..core.formats import detect
from ..core.recipes import render_name
from ..core.registry import Cancelled, ConversionError


def downloads_dir() -> Path:
    d = Path.home() / "Downloads"
    return d if d.exists() else Path.home()


def can_write(folder: Path) -> bool:
    """Actually try: os.access() says yes to read-only shares, OneDrive placeholders and folders
    protected by Windows' Controlled Folder Access."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".filemorph-", suffix=".tmp"):
            pass
        return True
    except OSError:
        return False


def writable_dir(preferred: Path) -> Path:
    """Use the preferred folder if we can write there, else Downloads/FileMorph."""
    if can_write(preferred):
        return preferred
    fallback = fallback_dir()
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def scan_folder(root: Path, limit: int) -> list[Path]:
    """Convertible files under a folder, in a stable order, stopping as soon as `limit` is
    reached (so dropping C:\\ or a huge photo library doesn't freeze the app)."""
    out: list[Path] = []
    stack = [root]
    while stack and len(out) < limit:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                entries = sorted(it, key=lambda e: e.name.lower())
        except OSError:
            continue
        subdirs = []
        for e in entries:
            try:
                if e.is_dir(follow_symlinks=False):
                    if not e.name.startswith((".", "$")):
                        subdirs.append(Path(e.path))
                elif e.is_file() and detect(Path(e.path)):
                    out.append(Path(e.path))
                    if len(out) >= limit:
                        break
            except OSError:
                continue
        stack.extend(reversed(subdirs))
    return out


def _unexpected(e: BaseException) -> str:
    from ..core.engine import _unexpected as unexpected
    return str(unexpected("batch", e))


class ConvertWorker(QObject):
    progress = Signal(int, float, str)   # file index, fraction of that file, status text
    file_done = Signal(int, list, str)   # file index, output paths, error message ("" = ok)
    finished = Signal(bool)              # True if cancelled

    def __init__(self, files: list[Path], dst_fmt: str, out_dir: Path | None, options: dict, combine: bool,
                 rename: str = "", subdirs: dict | None = None):
        super().__init__()
        self.files = files
        self.dst = dst_fmt
        self.out_dir = out_dir
        self.options = options
        self.combine = combine
        self.rename = rename  # a recipe's name pattern ("{name} {date}"), "" = the usual names
        # file -> folder (relative) it came from inside a dropped folder: with a chosen output folder,
        # results keep that structure instead of all landing in one folder
        self.subdirs = subdirs or {}
        self.cancel_event = threading.Event()
        self._fracs: list[float] = []
        self._lock = threading.Lock()

    def cancel(self):
        self.cancel_event.set()

    def _dir_for(self, f: Path) -> Path:
        if self.out_dir is None:
            return writable_dir(f.parent)
        sub = self.subdirs.get(f)
        return writable_dir(self.out_dir / sub if sub else self.out_dir)

    def _one(self, i: int, f: Path, report_progress) -> None:
        if self.cancel_event.is_set():
            raise Cancelled()
        report_progress(i, 0.0, "Starting")
        fmt = detect(f)
        if fmt and fmt.key == self.dst:  # already in the target format: keep the original
            self.file_done.emit(i, [str(f)], "")
            report_progress(i, 1.0, "")
            return
        try:
            outs = convert_file(f, self.dst, self._dir_for(f), self.options,
                                lambda frac, msg, _i=i: report_progress(_i, frac, msg),
                                self.cancel_event, render_name(self.rename, f, i + 1))
            self.file_done.emit(i, [str(o) for o in outs], "")
        except ConversionError as e:
            self.file_done.emit(i, [], str(e))
        report_progress(i, 1.0, "")

    def _overall(self, i: int, frac: float, msg: str) -> None:
        """Parallel runs: report the whole batch's progress as (files done, fraction of the next)."""
        with self._lock:
            self._fracs[i] = max(self._fracs[i], frac)
            total = sum(self._fracs)
        done = min(int(total), len(self.files) - 1)
        self.progress.emit(done, total - done if total < len(self.files) else 1.0, msg)

    @Slot()
    def run(self):
        i = 0
        try:
            if self.combine:
                self._run_combined()
            else:
                keys = {fmt.key for f in self.files if (fmt := detect(f)) and fmt.key != self.dst}
                workers = parallel_workers(keys, self.dst) if len(self.files) > 1 and keys else 1
                if workers > 1:
                    self._run_parallel(workers)
                else:
                    for i, f in enumerate(self.files):
                        self._one(i, f, self.progress.emit)
        except Cancelled:
            self.finished.emit(True)
            return
        except Exception as e:  # never let the thread die silently
            self.file_done.emit(i, [], _unexpected(e))
        self.finished.emit(False)

    def _run_parallel(self, workers: int):
        """Several files at once (images, media, documents through Pandoc): results and errors are
        reported per file exactly as in a one-at-a-time run."""
        from concurrent.futures import ThreadPoolExecutor
        self._fracs = [0.0] * len(self.files)
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="filemorph") as pool:
            futures = [pool.submit(self._one, i, f, self._overall) for i, f in enumerate(self.files)]
            cancelled = False
            for i, fut in enumerate(futures):
                try:
                    fut.result()
                except Cancelled:
                    cancelled = True
                except Exception as e:  # noqa: BLE001
                    self.file_done.emit(i, [], _unexpected(e))
                if self.cancel_event.is_set() and not cancelled:
                    cancelled = True
                    for f in futures:
                        f.cancel()
        if cancelled or self.cancel_event.is_set():
            raise Cancelled()

    def _run_combined(self):
        first = self.files[0]
        name = f"{first.stem} (combined).pdf" if len(self.files) > 1 else f"{first.stem}.pdf"
        out = self._dir_for(first) / name
        try:
            outs = merge_to_pdf(self.files, out, self.options,
                                lambda frac, msg: self.progress.emit(0, frac, msg), self.cancel_event)
            self.file_done.emit(0, [str(o) for o in outs], "")
        except ConversionError as e:
            self.file_done.emit(0, [], str(e))

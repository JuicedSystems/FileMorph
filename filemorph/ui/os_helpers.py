"""Opening files, folders and web pages the way the OS does."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices


def open_path(p: Path):
    if sys.platform == "win32":
        os.startfile(str(p))  # noqa: S606
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))


def reveal_path(p: Path):
    if sys.platform == "win32":
        # one pre-quoted argument: Explorer splits /select on commas, so paths must be quoted
        subprocess.Popen(f'explorer /select,"{p}"')  # noqa: S603,S607
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(p)])  # noqa: S603,S607
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p.parent)))


def open_url(url: str):
    QDesktopServices.openUrl(QUrl(url))

"""Regenerate requirements.lock: the exact, hash-checked versions release builds install.

    python packaging/lock.py            (needs `pip install uv`)

requirements.txt keeps the ranges FileMorph supports; the lock pins one tested set of them for
64-bit Windows / Python 3.12 (what CI builds with). Dependabot proposes bumps as pull requests,
and CI tests them before anything reaches a release.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cmd = [sys.executable, "-m", "uv", "pip", "compile", "requirements.txt", "requirements-build.txt",
       "--python-platform", "x86_64-pc-windows-msvc", "--python-version", "3.12",
       "--generate-hashes", "--no-header", "-o", "requirements.lock"]
sys.exit(subprocess.call(cmd, cwd=ROOT))

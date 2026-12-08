"""Write THIRD_PARTY_NOTICES.txt: every bundled component's name, version, licence and full licence
text, from the packages installed in this environment. Run before PyInstaller (CI and build.ps1 do);
the spec ships the file next to FileMorph.exe and the app's About page opens it.

    python packaging/make_notices.py [output]
"""
from __future__ import annotations

import importlib.metadata as md
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_ONLY = {"pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile", "pywin32-ctypes", "macholib",
              "setuptools", "pip", "wheel", "packaging", "uv"}
EXTRA = [  # components that aren't Python packages, or whose licence the package doesn't carry
    ("Python", sys.version.split()[0], "PSF-2.0", Path(sys.base_prefix) / "LICENSE.txt"),
    ("FFmpeg (bundled by imageio-ffmpeg)", "", "GPL-3.0-or-later (this build includes GPL components)",
     "FFmpeg is free software. Its source code is at https://ffmpeg.org/download.html and the build\n"
     "scripts for the bundled binary at https://github.com/imageio/imageio-binaries. Full licence:\n"
     "https://www.gnu.org/licenses/gpl-3.0.html"),
    ("Pandoc (bundled by pypandoc_binary)", "", "GPL-2.0-or-later", "pypandoc/files/copyright.pandoc"),
    ("PaddleOCR models (PP-OCRv6, bundled by RapidOCR)", "", "Apache-2.0",
     "Models from https://github.com/PaddlePaddle/PaddleOCR, licensed under the Apache License 2.0:\n"
     "https://www.apache.org/licenses/LICENSE-2.0"),
    ("Geist and Geist Mono fonts", "", "OFL-1.1", ROOT / "assets" / "fonts" / "OFL.txt"),
]


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def runtime_dists() -> list[md.Distribution]:
    """requirements.txt and everything they depend on (for this platform), without build tools."""
    wanted = []
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            wanted.append(re.split(r"[<>=!~;\[ ]", line, maxsplit=1)[0])
    seen: dict[str, md.Distribution] = {}
    while wanted:
        name = _norm(wanted.pop())
        if name in seen or name in BUILD_ONLY:
            continue
        try:
            dist = md.distribution(name)
        except md.PackageNotFoundError:
            continue  # e.g. pywin32 when not on Windows
        seen[name] = dist
        for req in dist.requires or []:
            if "extra ==" in req:
                continue
            if ";" in req:
                try:
                    from packaging.markers import Marker
                    if not Marker(req.split(";", 1)[1]).evaluate():
                        continue
                except Exception:
                    pass
            wanted.append(re.split(r"[<>=!~;\[ (]", req.strip(), maxsplit=1)[0])
    return sorted(seen.values(), key=lambda d: d.metadata["Name"].lower())


def licence_of(d: md.Distribution) -> str:
    m = d.metadata
    lic = m.get("License-Expression") or ""
    if not lic:
        classifiers = [c.split("::")[-1].strip() for c in m.get_all("Classifier") or [] if c.startswith("License ::")]
        lic = ", ".join(classifiers) or (m.get("License") or "").splitlines()[0:1] and (m.get("License") or "").splitlines()[0]
    return lic or "see licence text"


def licence_texts(d: md.Distribution) -> list[tuple[str, str]]:
    out = []
    for f in d.files or []:
        name = Path(str(f)).name.upper()
        if any(k in name for k in ("LICEN", "COPYING", "NOTICE", "AUTHORS")) and not name.endswith((".PY", ".PYC")):
            try:
                text = f.locate().read_text(encoding="utf-8", errors="replace").strip()
            except OSError:
                continue
            if text and all(text != t for _n, t in out):
                out.append((str(f), text))
    return out


def main(dst: Path) -> None:
    rule = "=" * 78
    parts = ["FileMorph third-party notices",
             "",
             "FileMorph is licensed under the GNU Affero General Public License v3.0 (see LICENSE).",
             "It includes the components below, each under its own licence. Corresponding source",
             "for every release is at https://github.com/JuicedSystems/FileMorph.",
             ""]
    dists = runtime_dists()
    summary = [f"  {d.metadata['Name']} {d.version}: {licence_of(d)}" for d in dists]
    summary += [f"  {n} {v}".rstrip() + f": {lic}" for n, v, lic, _t in EXTRA]
    parts += ["Components:", *summary, ""]
    for d in dists:
        parts += [rule, f"{d.metadata['Name']} {d.version}  ({licence_of(d)})", rule]
        texts = licence_texts(d)
        if not texts:
            home = d.metadata.get("Home-page") or next((u.split(",", 1)[-1].strip() for u in
                                                         d.metadata.get_all("Project-URL") or []), "")
            parts.append(f"No licence file in the package. Licence: {licence_of(d)}. {home}")
        for fname, text in texts:
            parts += [f"--- {fname} ---", text, ""]
        parts.append("")
    site = Path(md.distribution("pillow").locate_file(""))
    for name, ver, lic, text in EXTRA:
        parts += [rule, f"{name} {ver}".rstrip() + f"  ({lic})", rule]
        if isinstance(text, Path) or (isinstance(text, str) and text.endswith((".txt", ".pandoc"))):
            p = text if isinstance(text, Path) else site / text
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = f"(licence file {p.name} not found in this build environment)"
        parts += [text.strip(), ""]
    dst.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"{dst}: {len(dists)} packages + {len(EXTRA)} other components")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "THIRD_PARTY_NOTICES.txt")

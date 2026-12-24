# PyInstaller spec — build with:  pyinstaller packaging/filemorph.spec --noconfirm
# Produces dist/FileMorph/FileMorph.exe (one-folder build: fast startup, installer packs it).
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).parent  # noqa: F821 (SPECPATH is injected by PyInstaller)

datas, binaries, hiddenimports = [], [], []


_UNUSED = (
    "pymupdf/layout", "pymupdf/mupdf-devel",            # optional AI layout models; C headers
    # onnxruntime: only the inference runtime runs the OCR models; its training / model-conversion
    # tools aren't needed
    "onnxruntime/transformers", "onnxruntime/quantization", "onnxruntime/tools", "onnxruntime/datasets",
    "onnxruntime/training",
    # Qt: FileMorph's UI is English only and never uses the network (updates go through Velopack)
    "PySide6/translations", "PySide6/Qt/translations", "/plugins/tls/", "/plugins/networkinformation/",
    "Qt6Network", "QtNetwork",
    "opengl32sw",                 # Qt's software OpenGL: the UI is plain widgets, it never uses OpenGL
    "opencv_videoio_ffmpeg",      # OpenCV's own FFmpeg: only for cv2.VideoCapture, which nothing calls
)


def _unused(path: str) -> bool:
    """Bundled files FileMorph never uses (see _UNUSED)."""
    p = path.replace("\\", "/")
    return any(u in p for u in _UNUSED)


# Packages that ship native binaries or data files (pandoc.exe, ffmpeg.exe, MuPDF, libheif, ...)
for pkg in ("pypandoc", "imageio_ffmpeg", "pymupdf", "pillow_heif", "vtracer", "pdf2docx",
            "pdfplumber", "pdfminer", "docx", "pptx", "openpyxl", "odf", "xlrd", "velopack",
            "rapidocr", "onnxruntime", "pyclipper", "shapely", "omegaconf"):  # OCR engine + its models
    d, b, h = collect_all(pkg, filter_submodules=lambda name: not name.startswith("pymupdf.layout"))
    datas += [x for x in d if not _unused(x[0])]
    binaries += [x for x in b if not _unused(x[0])]
    hiddenimports += h

datas += [(str(ROOT / "assets" / "icon.ico"), "assets"), (str(ROOT / "assets" / "icon.png"), "assets"),
          (str(ROOT / "assets" / "fonts"), "assets/fonts"),   # Geist + Geist Mono (OFL) for the Morph UI
          (str(ROOT / "LICENSE"), ".")]                       # AGPL-3.0 text ships with the app
if (ROOT / "THIRD_PARTY_NOTICES.txt").exists():           # written by packaging/make_notices.py
    datas += [(str(ROOT / "THIRD_PARTY_NOTICES.txt"), ".")]
hiddenimports += ["PySide6.QtSvg"]
if sys.platform == "win32":
    hiddenimports += ["win32com", "win32com.client", "pythoncom", "pywintypes", "winreg"]

a = Analysis(  # noqa: F821
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["pymupdf.layout", "onnxruntime.training", "onnxruntime.transformers", "onnxruntime.quantization", "tkinter", "matplotlib", "IPython", "notebook", "pytest", "scipy",
              "PySide6.QtWebEngineCore", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.Qt3DCore",
              "PySide6.QtNetwork"],
    noarchive=False,
)
# PyInstaller's own pymupdf hook (pyinstaller-hooks-contrib 2026.10+) collects the package's data
# files again, including the layout module's models. With the module itself excluded, that leaves a
# pymupdf/layout folder holding only data: Python then imports it as an empty package instead of
# reporting it missing, and `import pymupdf` fails in the built app. So drop them here as well.
a.datas = [x for x in a.datas if not _unused(x[0])]
a.binaries = [x for x in a.binaries if not _unused(x[0])]

pyz = PYZ(a.pure)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FileMorph",
    icon=str(ROOT / "assets" / "icon.ico"),
    version=str(ROOT / "packaging" / "version_info.txt"),
    console=False,          # windowed app: no console flash
    upx=False,              # UPX triggers antivirus false positives
    disable_windowed_traceback=False,
)

coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="FileMorph",
)

"""Convert every sample to every format FileMorph offers for it and validate the output.

usage: python tests/run_matrix.py <samples_dir> <out_dir> [--only pdf,docx] [--jobs 2]
Set FILEMORPH_NO_LIBREOFFICE=1 to test the built-in (no Office) engines.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")


def validate(p: Path, fmt: str) -> str | None:
    """Return an error string, or None if the file looks like a valid `fmt`."""
    if p.is_dir():
        return None
    if p.stat().st_size == 0:
        return "empty file"
    try:
        if fmt == "trace":
            import re as _re
            text = p.read_text(encoding="utf-8")
            fills = set(_re.findall(r'fill="([^"]+)"', text))
            if "<path" not in text or fills - {"#000000"}:
                return f"trace: expected black paths only, got fills {fills}"
            fmt = "svg"
        if fmt == "ocrpdf":
            import pymupdf
            with pymupdf.open(p) as d:
                if not d[0].get_text().strip():
                    return "searchable PDF has no text layer"
            return None
        if fmt in ("pages", "split", "rotate"):
            fmt = "pdf"
        if fmt == "resize":
            fmt = p.suffix[1:].lower()
            fmt = {"jpeg": "jpg", "tif": "tiff"}.get(fmt, fmt)
        if fmt == "shrink":
            fmt = p.suffix[1:].lower()
            fmt = {"jpeg": "jpg", "tif": "tiff", "m4v": "mp4"}.get(fmt, fmt)
            orig = SOURCES.get(p.name)
            if orig and p.stat().st_size >= orig.stat().st_size:
                return f"not smaller ({p.stat().st_size} >= {orig.stat().st_size})"
            if fmt in ("pdf",):
                import pymupdf
                with pymupdf.open(p) as a, pymupdf.open(orig) as b:
                    if a.page_count != b.page_count:
                        return "page count changed"
        if fmt in ("pdf", "svg"):
            import pymupdf
            with pymupdf.open(p) as d:
                if d.page_count < 1:
                    return "no pages"
        elif fmt in ("png", "jpg", "webp", "gif", "tiff", "bmp", "ico", "avif"):
            from PIL import Image
            with Image.open(p) as im:
                im.load()
                if im.width < 8:
                    return f"tiny image {im.size}"
        elif fmt == "docx":
            import docx
            d = docx.Document(p)
            if not any(par.text.strip() for par in d.paragraphs) and not d.tables and not d.inline_shapes:
                return "docx has no content"
        elif fmt == "pptx":
            from pptx import Presentation
            if len(Presentation(p).slides) < 1:
                return "no slides"
        elif fmt in ("xlsx",):
            import openpyxl
            wb = openpyxl.load_workbook(p)
            if not any(ws.max_row >= 1 and ws.cell(1, 1).value is not None for ws in wb.worksheets):
                return "empty workbook"
        elif fmt in ("csv", "tsv", "txt", "md", "html", "json", "rtf"):
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            if len(text.strip()) < 3:
                return "almost empty text"
            if fmt == "json":
                json.loads(text)
        elif fmt in ("doc", "xls", "ppt"):
            if p.read_bytes()[:4] != b"\xd0\xcf\x11\xe0":
                return "not an OLE2 office file"
        elif fmt in ("odt", "ods", "odp", "epub"):
            import zipfile
            if not zipfile.is_zipfile(p):
                return "not a zip container"
        elif fmt in ("mp3", "wav", "m4a", "flac", "ogg", "opus", "mp4", "mov", "mkv", "webm", "avi"):
            from filemorph.core.converters.media import probe
            info = probe(p)
            if info["duration"] < 0.3:
                return f"duration {info['duration']}"
            if fmt in ("mp4", "mov", "mkv", "webm", "avi") and not info["video"]:
                return "no video stream"
    except Exception as e:  # noqa: BLE001
        return f"invalid: {type(e).__name__}: {e}"
    return None


# Options a target needs to do something useful with the small generated samples
MATRIX_OPTS = {"resize": {"max_side": 64}, "pages": {"pdf_pages": "1"}}
SOURCES: dict[str, Path] = {}  # shrunk output name -> original, for the "is it smaller" check
SCAN_WORDS = ("INVOICE", "Northwind", "Widget", "Gadget", "149.00")


def one(sample: str, dst: str, out_root: str):
    from filemorph.core.engine import convert_file
    from filemorph.core.formats import detect
    src = Path(sample)
    prefix = "" if src.stem == "sample" else f"{src.stem}_"  # scan.pdf and sample.pdf: separate folders
    out = Path(out_root) / f"{prefix}{src.suffix[1:]}_to_{dst}"
    out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    try:
        files = convert_file(src, dst, out, dict(MATRIX_OPTS.get(dst, {})))
        for f in files:
            SOURCES[f.name] = src
        errs = [e for f in files if (e := validate(f, dst))]
        if src.stem == "scan" and dst in ("txt", "docx", "xlsx", "ocrpdf", "html") and not errs:
            errs = check_scan_words(files[0], dst)
        status = "FAIL" if errs else "ok"
        detail = "; ".join(errs) if errs else f"{len(files)} file(s)"
    except Exception as e:  # noqa: BLE001
        if (dst in ("txt", "docx", "xlsx", "ocrpdf", "html") and src.stem != "scan"
                and str(e).startswith("No text found")):
            status, detail = "ok", "no text in this picture (correct)"  # a photo, not a document
        elif dst == "ocrpdf" and src.stem != "scan" and "already has selectable text" in str(e):
            status, detail = "ok", "already searchable (correct)"
        elif dst == "split" and "only one page" in str(e):
            status, detail = "ok", "one page, nothing to split (correct)"
        elif dst == "shrink" and str(e).startswith("Already as small"):
            status, detail = "ok", "already compact (no file written)"  # the right answer for a lean sample
            if any(out.iterdir()):
                status, detail = "FAIL", "said 'already compact' but left a file behind"
        else:
            status, detail = "ERR", f"{type(e).__name__}: {str(e)[:160]}"
    return detect(src).key, dst, status, detail, time.time() - t


def check_scan_words(f: Path, dst: str) -> list[str]:
    """OCR quality: the words of the scanned invoice must come back."""
    if dst in ("txt", "html"):
        text = f.read_text(encoding="utf-8")
    elif dst == "docx":
        import docx
        d = docx.Document(f)
        text = " ".join([p.text for p in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells])
    elif dst == "xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(f)
        cells = [c for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.value is not None]
        if not any(c.value == 149 for c in cells):
            return ["OCR total 149.00 isn't a number cell"]
        text = " ".join(str(c.value) for c in cells) + " 149.00"
    else:
        import pymupdf
        with pymupdf.open(f) as d:
            text = d[0].get_text()
    missing = [w for w in SCAN_WORDS if w not in text]
    return [f"OCR missed {missing}"] if missing else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("samples")
    ap.add_argument("out")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    from filemorph.core.converters import build_registry
    from filemorph.core.formats import detect
    reg = build_registry()
    only = set(filter(None, a.only.split(",")))
    tasks = []
    for s in sorted(Path(a.samples).iterdir()):
        f = detect(s)
        if f is None or (only and f.key not in only):
            continue
        for d in sorted(reg.targets(f.key)):
            tasks.append((str(s), d))
    print(f"{len(tasks)} conversions", flush=True)
    results = []
    with ProcessPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(one, s, d, a.out) for s, d in tasks]
        for fu in as_completed(futs):
            r = fu.result()
            results.append(r)
            if r[2] != "ok":
                print(f"  {r[2]:4} {r[0]:>5} -> {r[1]:<5} {r[3]}", flush=True)
    ok = sum(r[2] == "ok" for r in results)
    slow = sorted(results, key=lambda r: -r[4])[:5]
    print(f"\n{ok}/{len(results)} passed. Slowest: " + ", ".join(f"{r[0]}->{r[1]} {r[4]:.1f}s" for r in slow))
    Path(a.out, "results.json").write_text(json.dumps(results, indent=1))
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()

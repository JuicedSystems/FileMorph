"""PDF page tools: pick or remove pages (also reorders them), split into several PDFs, rotate."""
from __future__ import annotations

import re
from pathlib import Path

from ..registry import ConversionError, Ctx, Registry
from .pdf import open_pdf

SPLIT_EVERY = [("1 page", 1), ("2", 2), ("5", 5), ("10", 10)]
ROTATIONS = [("↻ 90°", 90), ("180°", 180), ("↺ 90°", 270)]
PAGES_HELP = "e.g. 1-3, 5, 8-"


def parse_pages(spec: str, n: int) -> list[int]:
    """'1-3, 5, 8-' -> 0-based page numbers, in the order written. '5-1' runs backwards, '8-' runs to
    the end, '-3' starts at page 1, 'last' is the last page. Raises ConversionError with a friendly
    message for anything it can't read or that is outside 1..n."""
    text = (spec or "").strip().lower()
    if not text:
        raise ConversionError(f"Type which pages, for example {PAGES_HELP} (this PDF has {n}).")
    text = re.sub(r"\s*[-–—]\s*", "-", text)
    out: list[int] = []
    for part in re.split(r"[,;\s]+", text):
        if not part:
            continue
        part = part.replace("last", str(n)).replace("end", str(n))
        m = re.fullmatch(r"(\d+)?(-)?(\d+)?", part)
        if not m or not (m[1] or m[3]) or (not m[2] and m[3]):
            raise ConversionError(f"“{part}” isn't a page or a range. Use something like {PAGES_HELP}.")
        a = int(m[1]) if m[1] else 1
        b = (int(m[3]) if m[3] else n) if m[2] else a
        for p in (a, b):
            if p < 1 or p > n:
                raise ConversionError(f"There's no page {p}: this PDF has {n} page{'s' if n != 1 else ''}.")
        step = 1 if b >= a else -1
        out.extend(range(a - 1, b - 1 + step, step))
    if not out:
        raise ConversionError(f"Type which pages, for example {PAGES_HELP} (this PDF has {n}).")
    return out


def pick_pages(src: Path, dst: Path, ctx: Ctx):
    with open_pdf(src) as doc:
        n = doc.page_count
        chosen = parse_pages(ctx.opt("pdf_pages", ""), n)
        if ctx.opt("pages_mode", "keep") == "remove":
            gone = set(chosen)
            chosen = [i for i in range(n) if i not in gone]
            if not chosen:
                raise ConversionError("That would remove every page. Leave at least one.")
        ctx.progress(0.3, "Picking pages")
        doc.select(chosen)  # keeps links and bookmarks that still point at a kept page
        doc.save(dst, garbage=3, deflate=True)


def split_pdf(src: Path, dst: Path, ctx: Ctx):
    import pymupdf
    every = max(1, int(ctx.opt("split_every", 1) or 1))
    with open_pdf(src) as doc:
        n = doc.page_count
        if n == 1:
            raise ConversionError("This PDF has only one page, so there's nothing to split.")
        width = max(2, len(str(n)))
        outs = []
        for start in range(0, n, every):
            end = min(n, start + every) - 1
            ctx.progress(start / n, f"Page {start + 1} of {n}")
            part = pymupdf.open()
            part.insert_pdf(doc, from_page=start, to_page=end)
            label = (f"page {start + 1:0{width}d}" if start == end
                     else f"pages {start + 1:0{width}d}-{end + 1:0{width}d}")
            out = dst.with_name(f"{dst.stem} - {label}.pdf")
            part.save(out, garbage=3, deflate=True)
            part.close()
            outs.append(out)
    return outs


def rotate_pdf(src: Path, dst: Path, ctx: Ctx):
    angle = int(ctx.opt("rotate_angle", 90) or 90)
    with open_pdf(src) as doc:
        n = doc.page_count
        spec = str(ctx.opt("rotate_pages", "") or "").strip()
        which = sorted(set(parse_pages(spec, n))) if spec else range(n)
        for i in which:
            page = doc[i]
            page.set_rotation((page.rotation + angle) % 360)
        ctx.progress(0.6, "Rotating pages")
        doc.save(dst, garbage=3, deflate=True)


def register(reg: Registry) -> None:
    reg.add("pdf", "pages", pick_pages, label="Picking pages")
    reg.add("pdf", "split", split_pdf, multi=True, label="Splitting PDF")
    reg.add("pdf", "rotate", rotate_pdf, label="Rotating pages")

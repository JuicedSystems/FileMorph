"""SHRINK: the same file, smaller. Format and extension stay; only weight goes.

Options:
  shrink_strength  light | balanced | strong
  shrink_target    "fit under" size in MB (0 = no target). With a target, gentler settings are tried
                   first and harsher ones only as needed, so the result is as good as fits.
If the result isn't clearly smaller the original is already compact, and nothing is written (better
than handing back a "smaller" file that isn't).
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from ..registry import ConversionError, Ctx, Registry

STRENGTHS = ("light", "balanced", "strong")
MIN_SAVING = 0.03  # under 3% smaller isn't worth a second file

PHOTO = ["jpg", "webp", "avif", "tiff"]
OFFICE = ["docx", "pptx", "xlsx"]
VIDEO = ["mp4", "mov", "mkv", "webm"]
AUDIO = ["mp3", "m4a", "ogg", "opus"]
SOURCES = ["pdf", "png", *PHOTO, *OFFICE, *VIDEO, *AUDIO]

#                   quality, longest side (None = keep)
_PHOTO = {"light": (85, None), "balanced": (75, 2560), "strong": (60, 1600)}
_PNG_SIDE = {"light": None, "balanced": 2560, "strong": 1600}
_OFFICE = {"light": (85, 2560), "balanced": (75, 1920), "strong": (60, 1280)}
_PDF = {"light": (200, 80), "balanced": (150, 70), "strong": (96, 55)}  # target dpi, JPEG quality
_VIDEO = {"light": (24, None), "balanced": (28, 1080), "strong": (32, 720)}  # CRF, max height
_AUDIO = {"light": 160, "balanced": 128, "strong": 80}  # kbps


def strength(ctx: Ctx) -> str:
    s = ctx.opt("shrink_strength", "balanced")
    return s if s in STRENGTHS else "balanced"


def human(n: float) -> str:
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("bytes", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"  # pragma: no cover


TARGETS = [("Any", 0), ("25 MB", 25), ("10 MB", 10), ("5 MB", 5), ("2 MB", 2)]


def target_bytes(ctx: Ctx) -> int:
    try:
        mb = float(ctx.opt("shrink_target", 0) or 0)
    except (TypeError, ValueError):
        mb = 0
    return int(mb * 1024 * 1024) if mb > 0 else 0


def _fit_target(src: Path, dst: Path, ctx: Ctx, attempts) -> None:
    """Run attempts (callables that write dst), gentlest first, until dst fits the target size."""
    limit = target_bytes(ctx)
    if src.stat().st_size <= limit:
        raise ConversionError(f"{src.name} is already under {human(limit)}.")
    smallest = 0
    attempts = list(attempts)
    for i, attempt in enumerate(attempts):
        ctx.progress(i / len(attempts), "Making it fit")
        dst.unlink(missing_ok=True)
        attempt()
        size = dst.stat().st_size if dst.exists() else 0
        if size and size <= limit:
            return
        smallest = min(smallest or size, size) if size else smallest
    dst.unlink(missing_ok=True)
    raise ConversionError(f"Couldn't get {src.name} under {human(limit)}"
                          + (f" (the smallest was {human(smallest)})" if smallest else "")
                          + ". Pick a bigger size.")


def _check_smaller(src: Path, dst: Path) -> None:
    before, after = src.stat().st_size, dst.stat().st_size if dst.exists() else 0
    if after == 0 or after > before * (1 - MIN_SAVING):
        dst.unlink(missing_ok=True)
        raise ConversionError(f"Already as small as it gets: {src.name} can't be shrunk further"
                              + (" at this strength." if after else "."))


# ------------------------------------------------------------------ images
def _fit(im, side):
    from PIL import Image
    if side and max(im.size) > side:
        im = im.copy()
        im.thumbnail((side, side), Image.LANCZOS)
    return im


def _save_photo(im, out, fmt: str, q: int, info: dict, exif: bytes | None = None) -> None:
    kw: dict = {}
    if info.get("icc_profile") and im.mode in ("RGB", "RGBA", "L", "LA"):
        kw["icc_profile"] = info["icc_profile"]  # colours stay right
    # EXIF (date taken, camera...) is kept; its embedded thumbnail is dropped (only weight)
    from .images import save_with_exif
    if fmt == "jpg":
        if im.mode not in ("RGB", "L"):
            from .images import _flatten
            im = _flatten(im)
        save_with_exif(im, out, "JPEG", exif, quality=q, optimize=True, progressive=True, subsampling=2, **kw)
    elif fmt == "webp":
        save_with_exif(im, out, "WEBP", exif, quality=q, method=6, **kw)
    elif fmt == "avif":
        save_with_exif(im, out, "AVIF", exif, quality=q, **kw)
    elif fmt == "tiff":
        if im.mode in ("RGB", "L"):
            save_with_exif(im, out, "TIFF", exif, compression="jpeg", quality=q, **kw)
        else:
            save_with_exif(im, out, "TIFF", exif, compression="tiff_adobe_deflate", **kw)
    else:
        raise AssertionError(fmt)


_PHOTO_SIDES = [None, 3840, 2560, 1920, 1600, 1280, 1024, 800, 640]


def shrink_photo(src: Path, dst: Path, ctx: Ctx):
    from PIL import ImageOps
    from .images import _normalise_mode, keep_mtime, open_image, photo_exif
    im = open_image(src)
    info = dict(im.info)
    exif = photo_exif(im, ctx)
    if getattr(im, "n_frames", 1) > 1 and ctx.src_fmt == "webp":
        raise ConversionError("Animated images can't be shrunk yet. Try converting it to MP4 instead.")
    ctx.progress(0.2, "Making it smaller")
    base = _normalise_mode(ImageOps.exif_transpose(im) or im)
    limit = target_bytes(ctx)
    if limit:
        if src.stat().st_size <= limit:
            raise ConversionError(f"{src.name} is already under {human(limit)}.")
        _photo_to_target(base, dst, ctx, info, exif, limit)
    else:
        q, side = _PHOTO[strength(ctx)]
        _save_photo(_fit(base, side), dst, ctx.src_fmt, q, info, exif)
    _check_smaller(src, dst)
    keep_mtime(src, dst)


def _photo_to_target(base, dst: Path, ctx: Ctx, info: dict, exif, limit: int) -> None:
    """Largest picture first; at each size, the best quality that fits (binary search)."""
    fmt = ctx.src_fmt
    smallest = 0
    for n, side in enumerate(s for s in _PHOTO_SIDES if s is None or s < max(base.size)):
        ctx.progress(0.2 + 0.7 * n / len(_PHOTO_SIDES), "Making it fit")
        im = _fit(base, side)

        def size_at(q):
            buf = io.BytesIO()
            _save_photo(im, buf, fmt, q, info, exif)
            return buf.getvalue()

        lo, hi, best = 35, 92, None
        data = size_at(lo)
        smallest = min(smallest or len(data), len(data))
        if len(data) > limit:
            continue  # even low quality is too big at this size: go smaller
        best = data
        while hi - lo > 3:
            mid = (lo + hi) // 2
            data = size_at(mid)
            if len(data) <= limit:
                lo, best = mid, data
            else:
                hi = mid
        dst.write_bytes(best)
        return
    raise ConversionError(f"Couldn't get this picture under {human(limit)}"
                          + (f" (the smallest was {human(smallest)})" if smallest else "") + ". Pick a bigger size.")


def _png_bytes(im, palette: bool, exif: bytes | None = None) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    if palette and im.mode not in ("P", "1", "L"):
        im = im.convert("RGBA").quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    from .images import save_with_exif
    save_with_exif(im, buf, "PNG", exif, optimize=True)
    return buf.getvalue()


def _png_once(im, side, palette_mode: str, exif) -> bytes:
    """palette_mode: "no" | "auto" (palette when it saves 30%+) | "yes"."""
    im = _fit(im, side)
    data = _png_bytes(im, False, exif) if palette_mode != "yes" else None
    if palette_mode != "no":
        pal = _png_bytes(im, True, exif)
        if data is None or len(pal) < len(data) * 0.7:
            data = pal
    return data


def shrink_png(src: Path, dst: Path, ctx: Ctx):
    from .images import _normalise_mode, open_image, photo_exif
    im = open_image(src)
    exif = photo_exif(im, ctx)
    ctx.progress(0.2, "Making it smaller")
    im = _normalise_mode(im)
    if target_bytes(ctx):
        steps = [(None, "no"), (None, "auto"), (None, "yes")] + [(s, "yes") for s in _PHOTO_SIDES[1:]
                                                                 if s < max(im.size)]
        _fit_target(src, dst, ctx, [lambda s=s, m=m: dst.write_bytes(_png_once(im, s, m, exif)) for s, m in steps])
    else:
        s = strength(ctx)
        dst.write_bytes(_png_once(im, _PNG_SIDE[s], "no" if s == "light" else "auto", exif))
    _check_smaller(src, dst)


# ------------------------------------------------------------------ PDF
_PDF_LADDER = [(200, 80), (150, 70), (120, 60), (96, 55), (72, 45), (60, 35)]


def shrink_pdf(src: Path, dst: Path, ctx: Ctx):
    if target_bytes(ctx):
        _fit_target(src, dst, ctx, [lambda d=d, q=q: _pdf_once(src, dst, ctx, d, q) for d, q in _PDF_LADDER])
    else:
        _pdf_once(src, dst, ctx, *_PDF[strength(ctx)])
    _check_smaller(src, dst)


def _pdf_once(src: Path, dst: Path, ctx: Ctx, dpi: int, q: int) -> None:
    from .pdf import open_pdf
    with open_pdf(src) as doc:
        ctx.progress(0.1, "Re-encoding pictures")
        try:
            doc.rewrite_images(dpi_threshold=dpi + dpi // 3, dpi_target=dpi, quality=q,
                               lossy=True, lossless=True, bitonal=True, color=True, gray=True)
        except Exception:
            pass  # unusual image types: still compact the rest
        ctx.progress(0.7, "Compacting")
        try:
            doc.subset_fonts()
        except Exception:
            pass
        doc.save(dst, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, clean=True,
                 use_objstms=1)


# ------------------------------------------------------------------ Word / PowerPoint / Excel
_OFFICE_LADDER = [(85, 2560), (75, 1920), (60, 1280), (50, 1024), (40, 800)]


def shrink_office(src: Path, dst: Path, ctx: Ctx):
    if target_bytes(ctx):
        _fit_target(src, dst, ctx, [lambda q=q, s=s: _office_once(src, dst, ctx, q, s) for q, s in _OFFICE_LADDER])
    else:
        _office_once(src, dst, ctx, *_OFFICE[strength(ctx)])
    _check_smaller(src, dst)


def _office_once(src: Path, dst: Path, ctx: Ctx, q: int, side: int) -> None:
    """Pictures inside the document are resized and re-encoded in place (same name, same format,
    so every reference to them still works); everything else is copied as-is, recompressed."""
    from PIL import Image, ImageOps
    try:
        zin = zipfile.ZipFile(src)
    except zipfile.BadZipFile as e:
        raise ConversionError("This file couldn't be opened — it may be damaged.") from e
    with zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        items = zin.infolist()
        for n, it in enumerate(items):
            ctx.progress(n / max(1, len(items)), "Shrinking pictures")
            data = zin.read(it.filename)
            ext = it.filename.rsplit(".", 1)[-1].lower()
            if "/media/" in it.filename and ext in ("jpg", "jpeg", "png") and len(data) > 60_000:
                try:
                    im = Image.open(io.BytesIO(data))
                    im.load()
                    small = _fit(ImageOps.exif_transpose(im) or im, side)
                    buf = io.BytesIO()
                    if ext == "png":
                        small.save(buf, "PNG", optimize=True)
                        alt = _png_bytes(small, True)
                        out = alt if len(alt) < buf.tell() * 0.7 else buf.getvalue()
                    else:
                        if small.mode not in ("RGB", "L"):
                            small = small.convert("RGB")
                        small.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
                        out = buf.getvalue()
                    if len(out) < len(data):
                        data = out
                except Exception:
                    pass  # an image Pillow can't read stays exactly as it was
            zi = zipfile.ZipInfo(it.filename, it.date_time)
            zi.compress_type = zipfile.ZIP_STORED if it.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zi.external_attr = it.external_attr
            zout.writestr(zi, data)


# ------------------------------------------------------------------ video & audio
def _video_budget(info, limit: int, audio_kbps: int) -> tuple[int, int | None]:
    """(video kbps, max height) to land under `limit` bytes; raises if it can't be watchable."""
    if not info.duration:
        raise ConversionError("This video's length can't be read, so it can't be fitted to a size.")
    total = limit * 8 / 1000 / info.duration * 0.92  # kbps, leaving room for the container
    video = int(total - (audio_kbps if info.audio else 0))
    if video < 120:
        raise ConversionError(f"This video is too long to fit in {human(limit)} and still be watchable. "
                              "Pick a bigger size.")
    height = 1080 if video >= 2500 else 720 if video >= 1200 else 540 if video >= 600 else 360
    return video, height


def shrink_video(src: Path, dst: Path, ctx: Ctx):
    from .media import _run_ffmpeg, probe, video_filters
    info = probe(src, ctx)
    if not info.video:
        raise ConversionError("This file has no video track.")
    limit = target_bytes(ctx)
    webm = ctx.src_fmt == "webm"
    a_kbps = 96 if webm else 128

    def encode(factor: float = 1.0):
        if limit:
            kbps, height = _video_budget(info, limit, a_kbps if limit > 8 * 1024 * 1024 else 64)
            kbps = int(kbps * factor)
            rate = ["-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k"]
            audio = f"{a_kbps if limit > 8 * 1024 * 1024 else 64}k"
        else:
            crf, height = _VIDEO[strength(ctx)]
            rate = None
            audio = f"{a_kbps}k"
        vf, tags = video_filters(info, f"scale=-2:'min({height},ih)':flags=lanczos" if height else "")
        if webm:
            v = ["-c:v", "libvpx-vp9", *(rate or ["-crf", str(crf + 8), "-b:v", "0"]), "-row-mt", "1",
                 "-deadline", "good", "-cpu-used", "4"]
            a = ["-c:a", "libopus", "-b:a", audio]
        else:  # the CPU encoder on purpose: SHRINK is about size, and x264 packs far tighter than GPUs
            v = ["-c:v", "libx264", "-preset", "medium", *(rate or ["-crf", str(crf)])]
            a = ["-c:a", "aac", "-b:a", audio]
        maps = ["-map", "0:v:0"] + (["-map", "0:a:0?", *a] if info.audio else ["-an"])
        extra = ["-movflags", "+faststart"] if ctx.src_fmt in ("mp4", "mov") else []
        _run_ffmpeg([*maps, *vf, *v, *tags, *extra, "-map_metadata", "0", str(dst)],
                    src, ctx, info.duration, "Shrinking video")

    if limit:
        if src.stat().st_size <= limit:
            raise ConversionError(f"{src.name} is already under {human(limit)}.")
        _fit_target(src, dst, ctx, [encode, lambda: encode(0.8), lambda: encode(0.6)])
    else:
        encode()
    _check_smaller(src, dst)


_AUDIO_CODEC = {"mp3": ["-c:a", "libmp3lame"], "m4a": ["-c:a", "aac"], "ogg": ["-c:a", "libvorbis"],
                "opus": ["-c:a", "libopus"]}


def shrink_audio(src: Path, dst: Path, ctx: Ctx):
    from .media import _run_ffmpeg, probe
    info = probe(src, ctx)
    if not info.audio:
        raise ConversionError("This file has no audio track.")
    limit = target_bytes(ctx)
    if limit:
        if src.stat().st_size <= limit:
            raise ConversionError(f"{src.name} is already under {human(limit)}.")
        if not info.duration:
            raise ConversionError("This file's length can't be read, so it can't be fitted to a size.")
        kbps = min(192, int(limit * 8 / 1000 / info.duration * 0.93))
        if kbps < 32:
            raise ConversionError(f"This recording is too long to fit in {human(limit)} and still sound "
                                  "acceptable. Pick a bigger size.")
    else:
        kbps = _AUDIO[strength(ctx)]
    _run_ffmpeg(["-vn", "-map", "0:a:0", *_AUDIO_CODEC[ctx.src_fmt], "-b:a", f"{kbps}k", "-map_metadata", "0",
                 str(dst)], src, ctx, info.duration, "Shrinking audio")
    _check_smaller(src, dst)


def register(reg: Registry) -> None:
    reg.add("pdf", "shrink", shrink_pdf, label="Shrinking PDF")
    reg.add("png", "shrink", shrink_png, label="Shrinking image")
    reg.add(PHOTO, "shrink", shrink_photo, label="Shrinking image")
    reg.add(OFFICE, "shrink", shrink_office, label="Shrinking pictures")
    reg.add(VIDEO, "shrink", shrink_video, label="Shrinking video", engine="ffmpeg")
    reg.add(AUDIO, "shrink", shrink_audio, label="Shrinking audio", engine="ffmpeg")


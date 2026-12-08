"""Which options each target offers (quality, size, pages...) and their remembered values.

Mixed into MorphController (controller.py), which provides the node, panel, settings,
registry and the other attributes used here.
"""
from __future__ import annotations

from ...core.formats import FORMATS, detect
from ...core.converters.images import EXIF_TARGETS, RASTER_OUT, RESIZE_SIZES, SIZES
from ...core.converters.documents import default_paper
from ...core.converters.media import GIF_LENGTHS
from ...core.converters.pages import PAGES_HELP, ROTATIONS, SPLIT_EVERY
from ...core.converters.shrink import TARGETS as SHRINK_TARGETS
from .ctl_common import BUILTIN_PDF_LAYOUT, PHOTO_SHRINK, QUALITY_TARGETS


class OptionsMixin:
    # ------------------------------------------------------------- options
    def _options_for(self, dst: str, src_keys: set[str] | None = None) -> list:
        """Option rows the All formats page (or the recipe editor) should show for this target."""
        out = []
        batch = src_keys is None
        src_keys = {detect(f).key for f in self.files} if batch else src_keys
        src_cats = {FORMATS[k].category for k in src_keys}
        fns = {e.fn.__name__ for k in src_keys for e in (self.registry.plan(k, dst) or [])}
        if batch and len(self.files) > 1 and dst == "pdf":
            out.append(("switch", "combine", "Combine into one PDF"))
        if dst in QUALITY_TARGETS:
            out.append(("slider", "quality", "Quality"))
        if dst in ("png", "jpg", "webp", "tiff") and src_cats & {"document", "sheet", "slides"}:
            out.append(("seg", "dpi", "Resolution", [("Screen", 96), ("Std", 150), ("Print", 300)], 150))
        if dst == "svg" and "image" in src_cats and "svg" not in src_keys:
            out.append(("seg", "svg_detail", "Detail", [("Simple", "simple"), ("Balanced", "balanced"),
                                                        ("Fine", "detailed")], "balanced"))
        if dst == "trace":
            out.append(("seg", "trace_detail", "Detail", [("Bold", "bold"), ("Balanced", "balanced"),
                                                          ("Fine", "fine")], "balanced"))
            out.append(("seg", "trace_darkness", "Darkness", [("Lighter", -25), ("Auto", 0), ("Darker", 25)], 0))
        if dst == "pdf" and fns & BUILTIN_PDF_LAYOUT:
            out.append(("seg", "page_size", "Page", [("Letter", "letter"), ("A4", "a4")], default_paper()))
        if dst == "gif" and "video" in src_cats:
            out.append(("seg", "gif_width", "Width", [("S", 360), ("M", 640), ("L", 960)], 640))
            out.append(("text", "gif_start", "Start at", "0:00", ""))
            out.append(("seg", "gif_length", "Length", GIF_LENGTHS, 0))
        if dst in ("mp4", "mov", "mkv", "webm") and "video" in src_cats:
            out.append(("seg", "video_mode", "Video", [("Fast when possible", "auto"), ("Re-encode", "encode")],
                        "auto"))
        if dst == "shrink":
            out.append(("seg", "shrink_strength", "Strength", [("Light", "light"), ("Balanced", "balanced"),
                                                               ("Strong", "strong")], "balanced"))
            out.append(("seg", "shrink_target", "Max", SHRINK_TARGETS, 0))
        if dst == "pages":
            out.append(("text", "pdf_pages", "Pages", PAGES_HELP, ""))
            out.append(("seg", "pages_mode", "These pages", [("Keep", "keep"), ("Remove", "remove")], "keep"))
        if dst == "split":
            out.append(("seg", "split_every", "One PDF per", SPLIT_EVERY, 1))
        if dst == "rotate":
            out.append(("seg", "rotate_angle", "Turn", ROTATIONS, 90))
            out.append(("text", "rotate_pages", "Pages", "all", ""))
        if dst == "resize":
            out.append(("seg", "max_side", "Longest side", RESIZE_SIZES, 1920))
        raster_dst = dst in RASTER_OUT and dst != "ico"
        if raster_dst and "image" in src_cats:
            out.append(("seg", "max_side", "Size", SIZES, 0))
        if "image" in src_cats and (dst in EXIF_TARGETS or dst == "resize"
                                    or (dst == "shrink" and src_keys & PHOTO_SHRINK)):
            out.append(("switch", "strip_location", "Remove location", True))
        return out

    def _default_options(self, dst: str) -> dict:
        """Options for a one-click pill conversion: last-used values."""
        from . import options as op
        return {spec[1]: op.saved_value(spec, self.settings) for spec in self._options_for(dst)
                if spec[1] not in op.BATCH_ONLY}

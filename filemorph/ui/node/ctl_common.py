"""Constants shared by the controller and its mixins."""
from __future__ import annotations

REPO_URL = "https://github.com/JuicedSystems/FileMorph"
MAX_FILES = 500
PILL_MAX = 5
RECIPE_CHIPS = 2   # at most this many recipe chips lead the pill
QUALITY_TARGETS = {"jpg", "webp", "avif", "mp4", "mov", "mkv", "webm", "resize"}
BUILTIN_PDF_LAYOUT = {"html_to_pdf", "doc_to_pdf", "sheet_to_pdf"}
PHOTO_SHRINK = {"jpg", "webp", "avif", "tiff", "png", "heic"}
MENU_CSS = ("QMenu{background:#12141c;border:1px solid rgba(255,255,255,26);border-radius:12px;padding:6px;color:#eef0f6}"
            "QMenu::item{padding:8px 22px 8px 14px;border-radius:8px}"
            "QMenu::item:selected{background:rgba(255,255,255,20)}"
            "QMenu::separator{height:1px;background:rgba(255,255,255,20);margin:5px 8px}"
            "QMenu::indicator{width:14px;height:14px;margin-left:4px}")

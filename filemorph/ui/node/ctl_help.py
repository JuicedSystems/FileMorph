"""Help menu, About, diagnostics, Office/LibreOffice help and Windows accessibility settings.

Mixed into MorphController (controller.py), which provides the node, panel, settings,
registry and the other attributes used here.
"""
from __future__ import annotations

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QSystemTrayIcon

from ... import __version__
from ...core.converters import build_registry
from ...core.converters import office
from ...core.formats import detect
from ..os_helpers import open_path, open_url
from . import style as st
from .ctl_common import REPO_URL


class HelpMixin:
    # ------------------------------------------------------------- help
    def copy_diagnostics(self):
        """Version, engines and recent errors to the clipboard, ready to paste into an issue."""
        from ...core import logs
        QGuiApplication.clipboard().setText(logs.diagnostics())
        self.tray.showMessage("FileMorph", "Diagnostic info copied. Paste it into your bug report; it lists "
                              "versions and recent errors, not your files.", QSystemTrayIcon.Information, 5000)

    def open_logs(self):
        from ...core import logs
        try:
            open_path(logs.logs_dir())
        except OSError:
            pass

    def show_about(self):
        from ...core.proc import resource_dir
        notices = resource_dir() / "THIRD_PARTY_NOTICES.txt"
        if not notices.exists():
            notices = resource_dir().parent / "THIRD_PARTY_NOTICES.txt"
        body = ("FileMorph is free software under the **GNU Affero General Public License v3.0**, with no "
                "warranty. Its source code is on GitHub.\n\n"
                "It's built on open-source components that keep their own licences, among them PySide6/Qt "
                "(LGPL-3.0), PyMuPDF (AGPL-3.0), FFmpeg (GPL), Pandoc (GPL-2.0+), Pillow (MIT-CMU), pandas "
                "(BSD-3), RapidOCR and its PaddleOCR models (Apache-2.0), ONNX Runtime (MIT), vtracer (MIT), "
                "Velopack (MIT) and the Geist fonts (SIL OFL 1.1).\n\n"
                "*Licence texts* has every component's full licence.")
        buttons = [("Source code", lambda: open_url(REPO_URL), "secondary")]
        if notices.exists():
            buttons.insert(0, ("Licence texts", lambda: open_path(notices), "primary"))
        self.panel.show_info("About", "star", st.INK, f"FileMorph {__version__}", "© 2026 Juiced Systems", body,
                             buttons)

    def _apply_accessibility(self):
        """Follow Windows: no idle animation when "Animation effects" is off, and the high-visibility
        colorway while a contrast theme is on (the user's own colorway comes back when it's off)."""
        from .system import animations_enabled, high_contrast
        self.node.animate_idle = animations_enabled()
        hc = high_contrast()
        if hc != getattr(self, "_hc", False):
            self._hc = hc
            cols = st.COLORWAYS["Contrast" if hc else self.colorway]
            self.node.set_colorway(cols)
            self.panel.set_colorway(cols)

    # ------------------------------------------------------------- Office / LibreOffice
    def _refresh_backends(self) -> None:
        """Pick up an Office or LibreOffice installed while FileMorph was running (no restart)."""
        if office.backend_name() is None and office.redetect():
            self.registry = build_registry()
            self.watch.registry = self.registry

    def _simple_layout(self, ok) -> bool:
        """Was a PDF made with the built-in layout from a file only Office lays out exactly?"""
        if self.target != "pdf" or office.backend_name() is not None:
            return False
        return any((f := detect(r[0])) and f.key in office.LAYOUT_NEEDS_OFFICE for r in ok)

    def show_office_help(self):
        p = self.panel
        name = office.backend_name()
        if name:
            p.show_info("Office files", "check", st.SUCCESS, f"Using {name}",
                        "Word, Excel and PowerPoint files convert with their exact layout, including "
                        ".doc, .ppt and PowerPoint to PDF or pictures.",
                        buttons=[("Done", p.show_home, "primary")])
            return
        body = ("FileMorph converts most files on its own. For these it needs **Microsoft Office** or the free "
                "**LibreOffice** (about 350 MB, from libreoffice.org):\n\n"
                "- PowerPoint (.pptx, .ppt) to **PDF or pictures**\n"
                "- Old Word files (.doc) and OpenDocument slides (.odp)\n"
                "- **Word and Excel to PDF with the exact page layout**: headers and footers, page breaks, "
                "fonts and colours. Without it FileMorph makes a simple, readable layout.\n\n"
                "Install LibreOffice with its default options, then click *Check again*. No restart needed.")
        p.show_info("Office files", "alert", st.DIM, "Exact Office layouts", "Needs the free LibreOffice", body,
                    buttons=[("Download LibreOffice (free)", lambda: open_url(office.LIBREOFFICE_URL), "primary"),
                             ("Check again", self._office_recheck, "secondary")])

    def _office_recheck(self):
        self._refresh_backends()
        if office.backend_name():
            self.show_office_help()
        else:
            self.panel.show_info("Office files", "alert", st.DANGER, "LibreOffice wasn't found",
                                 "If it's still installing, wait for it to finish. FileMorph looks in "
                                 "Program Files\\LibreOffice.",
                                 buttons=[("Check again", self._office_recheck, "primary"),
                                          ("Download LibreOffice (free)",
                                           lambda: open_url(office.LIBREOFFICE_URL), "link")])

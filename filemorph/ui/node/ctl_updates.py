"""User-initiated updates: check, download, install and the 'Updated to' message.

Mixed into MorphController (controller.py), which provides the node, panel, settings,
registry and the other attributes used here.
"""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QSystemTrayIcon

from ...core.updater import Updater, UpdateError, human_size
from .updates import UpdateRunner



class UpdatesMixin:
    # ------------------------------------------------------------- updates (user-initiated only)
    def _open_panel_for(self, show):
        """Run `show()` to fill the panel, then make sure the panel is open."""
        show()
        if not self.panel.isVisible():
            c = self.node.center_global()
            self.node.hide()
            self.panel.open_at(c, self.node.base, self._screen_rect(c))

    def check_updates(self):
        if self.updater is None:
            self.updater = Updater()
            self.update_runner = UpdateRunner(self.updater, self)
            self.update_runner.checked.connect(self._update_checked)
            self.update_runner.progress.connect(self.panel.set_update_progress)
            self.update_runner.downloaded.connect(self._update_downloaded)
        cur = self.updater.current_version()
        if not self.updater.available:
            self._open_panel_for(lambda: self.panel.show_updates("unavailable", current=cur,
                                                                 message=self.updater.why_unavailable))
            return
        pending = self.updater.pending_restart()
        if pending:
            self._open_panel_for(lambda: self.panel.show_updates(
                "ready", current=cur, version=pending, notes="", blocked=self._update_blocked()))
            return
        if self.update_runner.busy:
            return
        self._open_panel_for(lambda: self.panel.show_updates("checking", current=cur))
        self.update_runner.check()

    def _update_blocked(self) -> str:
        return "Finish the current conversion first." if self.worker else ""

    def _updates_page_open(self) -> bool:
        upd = getattr(self.panel, "updates", None)
        return self.panel.isVisible() and upd is not None and self.panel.stack.currentWidget() is upd

    def _update_checked(self, offer, err: str):
        cur = self.updater.current_version()
        if not self._updates_page_open():
            # The user moved on (or closed the panel) while we checked: don't yank them back.
            if offer is not None:
                self.offer = offer
                self.tray.showMessage("FileMorph", f"Version {offer.version} is available. "
                                      "Open ⋯ → Check for updates to install it.", QSystemTrayIcon.Information, 6000)
            return
        if err:
            self.panel.show_updates("error", current=cur, title="Couldn't check for updates", message=err)
        elif offer is None:
            self.panel.show_updates("current", current=cur)
        else:
            self.offer = offer
            size = human_size(offer.size_bytes) if offer.size_bytes else ""
            self.panel.show_updates("available", current=cur, version=offer.version, size=size,
                                    notes=offer.notes_markdown, blocked=self._update_blocked())

    def _install_update(self):
        if not self.offer or self._update_blocked() or self.update_runner.busy:
            return
        self.panel.show_updates("downloading", current=self.updater.current_version(),
                                version=self.offer.version, pct=0)
        self.update_runner.download(self.offer)

    def _update_downloaded(self, err: str):
        if err:
            self.panel.show_updates("error", current=self.updater.current_version(),
                                    title="Couldn't download the update", message=err)
            return
        self.panel.show_updates("installing", current=self.updater.current_version(), version=self.offer.version)
        QTimer.singleShot(700, lambda: self._apply(lambda: self.updater.apply_and_restart(self.offer)))

    def _restart_pending(self):
        if self._update_blocked():
            return
        self.panel.show_updates("installing", current=self.updater.current_version())
        QTimer.singleShot(500, lambda: self._apply(self.updater.apply_pending))

    def _apply(self, fn):
        """Hand over to Velopack: it closes FileMorph, swaps in the new version and relaunches it."""
        if self._update_blocked():
            # A conversion started while the update was downloading: Velopack exits the process
            # immediately, so wait. The downloaded update stays ready for "Restart to update".
            self.panel.show_updates("ready", current=self.updater.current_version(),
                                    version=getattr(self.offer, "version", "") or (self.updater.pending_restart() or ""),
                                    notes=getattr(self.offer, "notes_markdown", "") or "",
                                    blocked=self._update_blocked())
            return
        self.settings.sync()
        try:
            self.tray.hide()
            fn()
        except UpdateError as e:
            if QSystemTrayIcon.isSystemTrayAvailable():
                self.tray.show()
            self.panel.show_updates("error", current=self.updater.current_version(),
                                    title="Couldn't install the update", message=str(e))

    def show_updated(self, version: str):
        """Called after Velopack relaunches us on a new version."""
        if self.tucked and not self.node.isVisible():
            self.tray.showMessage("FileMorph", f"Updated to {version}", QSystemTrayIcon.Information, 5000)
            return
        self.node._set_caption([("ok", ""), ("text", f"Updated to {version}")])
        self.node.update()
        QTimer.singleShot(5000, lambda: self.node.mode == "idle" and setattr(self.node, "caption", None))

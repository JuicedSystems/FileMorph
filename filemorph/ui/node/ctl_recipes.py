"""Recipes (saved conversions) and watch folders.

Mixed into MorphController (controller.py), which provides the node, panel, settings,
registry and the other attributes used here.
"""
from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtWidgets import QSystemTrayIcon

from ...core.formats import FORMATS, detect
from ...core import recipes as rc
from ...core import shell



class RecipesMixin:
    # ------------------------------------------------------------- recipes
    def _recipe_targets(self) -> list[str]:
        """Every format a recipe can make (anything some file type converts to)."""
        keys = set()
        for k, f in FORMATS.items():
            if not f.output_only:
                keys |= set(self.registry.targets(k))
        return [k for k in FORMATS if k in keys]

    def _recipe_options(self, dst: str) -> list:
        srcs = {k for k, f in FORMATS.items() if not f.output_only and dst in self.registry.targets(k)}
        return self._options_for(dst, srcs)

    def show_recipes(self):
        self.recipes = rc.load() or self.recipes
        self._open_panel_for(lambda: self.panel.show_recipes(self.recipes))

    def _recipe_from_formats(self, target: str, options: dict):
        srcs = {detect(f).key for f in self.files}
        opts = {k: v for k, v in options.items() if k != "combine"}
        self.panel.show_recipe_editor(None, self.panel._editor_ctx,
                                      {"target": target, "options": opts, "name": rc.default_name(target, srcs),
                                       "sources": sorted(srcs)})

    def _store_recipes(self):
        try:
            rc.save(self.recipes)
        except OSError as e:
            self.tray.showMessage("FileMorph", f"Couldn't save recipes: {e}", QSystemTrayIcon.Warning, 5000)
        try:
            shell.install_recipes(self.recipes)  # Explorer's right-click menu (installed copies only)
        except Exception:
            pass
        self.watch.refresh()

    def _start_watch(self, r: rc.Recipe):
        r.watch_since = time.time()
        self.watch.ledger.baseline(r)  # what's there now is left alone
        self.watch.ledger.save()

    def _save_recipe(self, new: rc.Recipe):
        old = rc.find(self.recipes, new.id)
        if new.watching and (old is None or not old.watching or old.watch_dir != new.watch_dir):
            self._start_watch(new)
        if old is None:
            self.recipes.append(new)
        else:
            self.recipes[self.recipes.index(old)] = new
        self._store_recipes()
        self.panel.show_recipes(self.recipes)

    def _delete_recipe(self, rid: str):
        self.recipes = [r for r in self.recipes if r.id != rid]
        self.watch.ledger.forget(rid)
        self.watch.ledger.save()
        self._store_recipes()
        self.panel.show_recipes(self.recipes)

    def _set_watching(self, rid: str, on: bool):
        r = rc.find(self.recipes, rid)
        if r is None or r.watching == on:
            return
        r.watching = on and bool(r.watch_dir)
        if r.watching:
            self._start_watch(r)
        self._store_recipes()

    def _pause_watching(self, paused: bool):
        self.watch.set_paused(paused)

    def _watch_converted(self, r: rc.Recipe, src: str, outs: list, err: str):
        fmt = detect(Path(src))
        entry = {"from": fmt.ext.upper() if fmt else "?", "to": FORMATS[r.target].tag, "to_key": r.target,
                 "at": time.time()}
        if err:
            self.history.insert(0, dict(entry, name=Path(src).name, error=err))
        for o in outs[:1]:
            extra = f" (+{len(outs) - 1})" if len(outs) > 1 else ""
            self.history.insert(0, dict(entry, name=Path(o).name + extra, out=o))
        self.history = self.history[:20]
        self._save_history()
        self.panel.set_recent(self.history)

    def _watch_burst(self, name: str, ok: int, bad: int):
        msg = f"Converted {ok} file{'s' if ok != 1 else ''} with “{name}”." if ok else ""
        if bad:
            msg += f" {bad} file{'s' if bad != 1 else ''} couldn't be converted: see Recent."
        icon = QSystemTrayIcon.Warning if bad else QSystemTrayIcon.Information
        self.tray.showMessage("FileMorph", msg.strip(), icon, 5000)

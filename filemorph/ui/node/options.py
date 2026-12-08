"""Option rows ("Quality", "Remove location", "Pages"...) shared by the All formats page, the recipe
editor and one-click pill conversions, so every place shows and remembers options the same way.

An option spec is a tuple:
    ("switch", key, title, default)                 on/off
    ("slider", key, title)                          quality 50..100 (remembered as "quality")
    ("seg",    key, title, [(text, value)...], default)
    ("text",   key, title, placeholder, default)    short free text (page ranges, start time)
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLineEdit, QSlider, QWidget

from . import style as st

BATCH_ONLY = {"combine"}  # choices for one batch, never saved in a recipe


def default_of(spec):
    kind = spec[0]
    if kind == "switch":
        return spec[3] if len(spec) > 3 else False
    if kind == "slider":
        return 90
    if kind == "seg":
        return spec[4]
    if kind == "text":
        return spec[4] if len(spec) > 4 else ""
    return None


def _coerce(spec, v):
    d = default_of(spec)
    try:
        if spec[0] == "switch":
            return v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes", "on")
        if spec[0] == "slider":
            return max(1, min(100, int(v)))
        if spec[0] == "seg":
            v = type(d)(v)
            return v if v in [c[1] for c in spec[3]] else d
        if spec[0] == "text":
            return str(v)[:120]
    except (TypeError, ValueError):
        pass
    return d


def settings_key(spec) -> str:
    return "quality" if spec[0] == "slider" else f"opt_{spec[1]}"


def saved_value(spec, settings):
    """The value last used for this option (or its default)."""
    if spec[0] == "text":  # page ranges and times are about one file, not worth remembering
        return default_of(spec)
    return _coerce(spec, settings.value(settings_key(spec), default_of(spec)))


def remember(spec, settings, value) -> None:
    if spec[0] != "text":
        settings.setValue(settings_key(spec), value)


class _getter:
    """Reads an option row's current value: get(). `.widget` is the control (for tests and focus)."""

    def __init__(self, fn, widget):
        self._fn, self.widget = fn, widget

    def __call__(self):
        return self._fn()


def make_row(spec, value, on_change: Callable | None = None, slider_width: int = 150):
    """(row widget, getter) for one option."""
    from .panel import Switch, _label, _SegButton
    kind, title = spec[0], spec[2]
    value = _coerce(spec, value)
    row = QWidget()
    hl = QHBoxLayout(row)
    hl.setContentsMargins(0, 0, 0, 0)
    hl.addWidget(_label(title, 13, st.SOFT_TEXT))
    hl.addStretch(1)
    changed = on_change or (lambda _v: None)
    if kind == "switch":
        w = Switch()
        w.setAccessibleName(title)
        w.setChecked(bool(value))
        w.toggled.connect(lambda on: changed(bool(on)))
        hl.addWidget(w)
        return row, _getter(lambda: w.isChecked(), w)
    if kind == "slider":
        s = QSlider(Qt.Horizontal)
        s.setAccessibleName(title)
        s.setRange(50, 100)
        s.setFixedWidth(slider_width)
        s.setValue(int(value))
        s.setStyleSheet("QSlider::groove:horizontal{height:4px;background:rgba(255,255,255,40);border-radius:2px}"
                        f"QSlider::sub-page:horizontal{{background:{st.SWITCH_ON};border-radius:2px}}"
                        "QSlider::handle:horizontal{background:#fff;width:16px;height:16px;margin:-6px 0;"
                        "border-radius:8px}")
        val = _label(str(s.value()), 12, st.DIM)
        val.setFont(st.font(12, 600, mono=True))
        val.setFixedWidth(28)
        s.valueChanged.connect(lambda x: (val.setText(str(x)), changed(x)))
        s.setCursor(Qt.PointingHandCursor)
        hl.addWidget(s)
        hl.addWidget(val)
        return row, _getter(s.value, s)
    if kind == "seg":
        grp = QButtonGroup(row)
        for text, v in spec[3]:
            b = _SegButton(text, v)
            b.setAccessibleName(f"{title}: {text}")
            b.setChecked(v == value)
            grp.addButton(b)
            hl.addWidget(b)
        if not grp.checkedButton():
            grp.buttons()[0].setChecked(True)
        grp.buttonClicked.connect(lambda b: changed(b.value))
        return row, _getter(lambda: grp.checkedButton().value if grp.checkedButton() else default_of(spec), grp)
    if kind == "text":
        from .recipes_page import _field
        e = _field(QLineEdit(str(value)))
        e.setAccessibleName(title)
        e.setPlaceholderText(spec[3])
        e.setFixedWidth(150)
        e.setFixedHeight(32)
        e.textChanged.connect(changed)
        hl.addWidget(e)
        return row, _getter(lambda: e.text().strip(), e)
    raise ValueError(kind)

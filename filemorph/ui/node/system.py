"""Windows accessibility settings FileMorph follows: "Animation effects" and high contrast."""
from __future__ import annotations

import os
import sys


def animations_enabled() -> bool:
    """False when Windows' Settings → Accessibility → Visual effects → Animation effects is off
    (SPI_GETCLIENTAREAANIMATION), or FILEMORPH_REDUCE_MOTION is set."""
    if os.environ.get("FILEMORPH_REDUCE_MOTION"):
        return False
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        on = ctypes.c_int(1)
        if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0):
            return bool(on.value)
    except Exception:
        pass
    return True


def high_contrast() -> bool:
    """True when a Windows contrast theme is on (SPI_GETHIGHCONTRAST, HCF_HIGHCONTRASTON)."""
    if os.environ.get("FILEMORPH_HIGH_CONTRAST"):
        return True
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        class HIGHCONTRAST(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.UINT), ("dwFlags", wintypes.DWORD), ("lpszDefaultScheme", wintypes.LPWSTR)]

        hc = HIGHCONTRAST()
        hc.cbSize = ctypes.sizeof(HIGHCONTRAST)
        if ctypes.windll.user32.SystemParametersInfoW(0x0042, hc.cbSize, ctypes.byref(hc), 0):
            return bool(hc.dwFlags & 0x1)
    except Exception:
        pass
    return False

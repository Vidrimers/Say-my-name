"""Process DPI awareness + UI scale helper.

pythonw has no DPI-awareness manifest: without an explicit call Windows
bitmap-stretches the whole window at >100% scaling (blurry text and icons)
and GetSystemMetrics reports 100%-scale values. setup() must run before
any Tk window is created. CustomTkinter picks the real DPI up afterwards
and scales its own widgets, fonts and window geometry strings; raw tk
code (compact widget, toast, updater) uses px().
"""
from __future__ import annotations

import sys

SCALE = 1.0


def setup() -> float:
    """Enable DPI awareness and return the UI scale factor (dpi / 96)."""
    global SCALE
    if sys.platform != "win32":
        return SCALE
    try:
        import ctypes

        user32 = ctypes.windll.user32
        set_ctx = getattr(user32, "SetProcessDpiAwarenessContext", None)
        if set_ctx is not None:
            set_ctx(ctypes.c_void_p(-4))  # PER_MONITOR_AWARE_V2
        else:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR
            except Exception:
                user32.SetProcessDPIAware()
        # metrics are honest now: SM_CXICON is 32 at 100%, 40 at 125%
        big = user32.GetSystemMetrics(11)  # SM_CXICON
        if big:
            SCALE = big / 32.0
    except Exception:
        pass
    return SCALE


def px(value: int | float) -> int:
    """Scale a 100%-DPI pixel value to the current DPI."""
    return int(round(value * SCALE))


def unpx(value: int | float) -> int:
    """Convert a real-pixel value back to 100%-DPI units (for saving sizes)."""
    return int(round(value / SCALE)) if SCALE else int(value)

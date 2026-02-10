import ctypes
import sys

# Windows only
_WIN = sys.platform.startswith("win")

# DWM constants
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_MICA_EFFECT = 1029
DWMWA_WINDOW_CORNER_PREFERENCE = 33

# Rounded corners options
DWM_WINDOW_CORNER_DEFAULT = 0
DWM_WINDOW_CORNER_ROUND = 2


def set_dark_mode_titlebar(hwnd: int, dark: bool):
    if not _WIN:
        return

    try:
        value = ctypes.c_int(1 if dark else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(DWMWA_USE_IMMERSIVE_DARK_MODE),
            ctypes.byref(value),
            ctypes.sizeof(value)
        )
    except:
        pass


def apply_mica(hwnd: int):
    """Apply Windows 11 Mica effect to a window."""
    if not _WIN:
        return

    try:
        value = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(DWMWA_MICA_EFFECT),
            ctypes.byref(value),
            ctypes.sizeof(value)
        )
    except:
        pass


def apply_rounded_corners(hwnd: int):
    """Force Windows 11 rounded window corners."""
    if not _WIN:
        return

    try:
        value = ctypes.c_int(DWM_WINDOW_CORNER_ROUND)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(DWMWA_WINDOW_CORNER_PREFERENCE),
            ctypes.byref(value),
            ctypes.sizeof(value)
        )
    except:
        pass


def apply_win11_effects(hwnd: int, dark: bool):
    """Apply Mica + Rounded Corners + Titlebar Theme."""
    set_dark_mode_titlebar(hwnd, dark)
    apply_mica(hwnd)
    apply_rounded_corners(hwnd)

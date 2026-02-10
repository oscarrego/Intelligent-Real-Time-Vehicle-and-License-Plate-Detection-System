import ctypes
from ctypes import wintypes

# ============================================================
# Windows 11 Mica / Dark Title Bar API
# ============================================================

# DWM constants
DWMWA_SYSTEMBACKDROP_TYPE = 38          # Windows 11 22H2+
DWMWA_USE_IMMERSIVE_DARK_MODE = 20      # Dark title bar toggle

# Backdrop types
BACKDROP_AUTO = 0
BACKDROP_NONE = 1
BACKDROP_MICA = 2
BACKDROP_ACRYLIC = 3
BACKDROP_MICA_ALT = 4


def apply_mica(hwnd: int, dark_mode=True, mica_alt=False):
    """
    Apply Windows 11 Mica effect to a window.

    hwnd      = window handle (int(window.winId()))
    dark_mode = True/False (for white or black title text)
    mica_alt  = True → Mica Alt (stronger blur)
    """

    try:
        dwmapi = ctypes.windll.dwmapi
    except Exception:
        print("DWM API not available.")
        return

    # ================================
    # 1. Select Mica or Mica Alt
    # ================================
    backdrop = ctypes.c_int(BACKDROP_MICA_ALT if mica_alt else BACKDROP_MICA)

    try:
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_SYSTEMBACKDROP_TYPE),
            ctypes.byref(backdrop),
            ctypes.sizeof(backdrop)
        )
        print("Mica Applied")
    except Exception as e:
        print("Failed to apply Mica:", e)

    # ================================
    # 2. Dark or Light Title Bar
    # ================================
    try:
        dark = ctypes.c_int(1 if dark_mode else 0)
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(DWMWA_USE_IMMERSIVE_DARK_MODE),
            ctypes.byref(dark),
            ctypes.sizeof(dark)
        )
        print("Dark Mode Applied" if dark_mode else "Light Mode Applied")
    except Exception as e:
        print("Failed to apply title bar mode:", e)

# src/win32_utils.py
import ctypes
import platform

def is_windows():
    return platform.system().lower() == "windows"

# DWM attributes (best-effort)
# DWMWA_USE_IMMERSIVE_DARK_MODE = 20 (commonly used)
# DWMWA_SYSTEMBACKDROP_TYPE = 38 (Windows 11: 0=auto, 1=disabled, 2=mica, 3=tabbed)
# See: community references / apps using this pattern.
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_SYSTEMBACKDROP_TYPE = 38

def _dwm_set_window_attribute(hwnd, attribute, value, value_type=ctypes.c_int):
    """Helper wrapper around DwmSetWindowAttribute. Returns True on success."""
    try:
        if not is_windows():
            return False

        lib = ctypes.windll.dwmapi
        ptr = ctypes.byref(value_type(value))
        res = lib.DwmSetWindowAttribute(ctypes.c_void_p(hwnd),
                                        ctypes.c_uint(attribute),
                                        ptr,
                                        ctypes.sizeof(value_type))
        return res == 0
    except Exception:
        return False

def enable_mica(hwnd: int) -> bool:
    """
    Try to enable Mica backdrop for the given HWND.
    Returns True if call succeeded (or at least the API returned success).
    """
    try:
        # Request Mica (value 2) for DWMWA_SYSTEMBACKDROP_TYPE
        return _dwm_set_window_attribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, 2)
    except Exception:
        return False

def disable_mica(hwnd: int) -> bool:
    try:
        return _dwm_set_window_attribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, 1)
    except Exception:
        return False

def set_immersive_dark_mode(hwnd: int, enabled: bool) -> bool:
    """Toggle immersive dark title text / accents (best-effort)."""
    try:
        return _dwm_set_window_attribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if enabled else 0)
    except Exception:
        return False

import ctypes
import sys


_WIN = sys.platform.startswith("win")

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMWA_MICA_EFFECT_LEGACY = 1029
DWMWA_WINDOW_CORNER_PREFERENCE = 33

DWM_WINDOW_CORNER_ROUND = 2
BACKDROP_MICA = 2
BACKDROP_MICA_ALT = 4
BACKDROP_NONE = 1


class _Margins(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]


def _set_dwm_attribute(hwnd: int, attribute: int, value: int) -> bool:
    if not _WIN:
        return False

    try:
        data = ctypes.c_int(value)
        result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint(attribute),
            ctypes.byref(data),
            ctypes.sizeof(data),
        )
        return result == 0
    except Exception:
        return False


def set_dark_mode_titlebar(hwnd: int, dark: bool):
    return _set_dwm_attribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if dark else 0)


def apply_mica(hwnd: int, mica_alt: bool = False):
    if not _WIN:
        return False

    backdrop = BACKDROP_NONE
    if _set_dwm_attribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, backdrop):
        return True

    return _set_dwm_attribute(hwnd, DWMWA_MICA_EFFECT_LEGACY, 1)


def apply_rounded_corners(hwnd: int):
    return _set_dwm_attribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWM_WINDOW_CORNER_ROUND)


def extend_frame_into_client_area(hwnd: int):
    """
    Let DWM draw Mica behind the Qt client area. The Qt widgets must also avoid
    painting an opaque top-level background for the effect to be visible.
    """
    if not _WIN:
        return False

    try:
        margins = _Margins(-1, -1, -1, -1)
        result = ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(
            ctypes.c_void_p(hwnd),
            ctypes.byref(margins),
        )
        return result == 0
    except Exception:
        return False


def apply_win11_effects(hwnd: int, dark: bool, mica_alt: bool = False):
    set_dark_mode_titlebar(hwnd, dark)
    apply_mica(hwnd, mica_alt=mica_alt)
    extend_frame_into_client_area(hwnd)
    apply_rounded_corners(hwnd)

"""
Native application identity and icon setup.

Windows taskbar icons use the process AppUserModelID, not only QWidget icons.
Call set_windows_app_user_model_id() before QApplication is created, then call
configure_qt_application_icon(app). To replace the icon later, swap
assets/icons/app_icon.ico or set app_icon_path in settings.json.
"""

from __future__ import annotations

import ctypes
import sys

from PyQt6.QtGui import QIcon

from src.app_assets import get_app_icon_path
from src.settings_manager import get_setting


DEFAULT_APP_USER_MODEL_ID = "Oscar.Sentinel.RealtimeALPR"


def get_app_user_model_id() -> str:
    return str(get_setting("app_user_model_id", DEFAULT_APP_USER_MODEL_ID)).strip() or DEFAULT_APP_USER_MODEL_ID


def get_app_icon() -> QIcon:
    """Load the current configured application icon as a reusable QIcon."""
    path = get_app_icon_path()
    return QIcon(str(path)) if path.exists() else QIcon()


def set_windows_app_user_model_id(app_id: str | None = None) -> bool:
    """
    Register a native Windows AppUserModelID so the taskbar stops using
    the default Python icon. This should run before QApplication exists.
    """
    if not sys.platform.startswith("win"):
        return False

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            app_id or get_app_user_model_id()
        )
        return True
    except Exception:
        return False


def configure_qt_application_icon(app) -> QIcon:
    """
    Apply the central application icon to QApplication.
    Top-level windows inherit this, and apply_window_icon can enforce it.
    """
    icon = get_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)
    return icon


def apply_window_icon(window) -> None:
    """Apply the central application icon to any top-level Qt window."""
    icon = get_app_icon()
    if not icon.isNull():
        window.setWindowIcon(icon)

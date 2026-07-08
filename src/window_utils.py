from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QSizePolicy

from src import theme_manager


WORKSPACE_FLAGS = (
    Qt.WindowType.Window
    | Qt.WindowType.CustomizeWindowHint
    | Qt.WindowType.WindowTitleHint
    | Qt.WindowType.WindowCloseButtonHint
)


def prepare_mica_window(window, object_name: str | None = None):
    if object_name:
        window.setObjectName(object_name)

    window.setAutoFillBackground(False)

    window.setAttribute(
        Qt.WidgetAttribute.WA_TranslucentBackground,
        True
    )

    window.setStyleSheet("background: transparent;")


def apply_mica_effect(window, mica_alt: bool = False):
    try:
        from src.win_effects import apply_win11_effects

        apply_win11_effects(
            int(window.winId()),
            dark=theme_manager.current_theme == "DARK",
            mica_alt=False,
        )
    except Exception:
        pass


def configure_operational_workspace(window):
    """
    Operational workspaces use a close-only titlebar and are forced maximized.
    This blocks minimize/restore/resizing while keeping the native close button.
    """
    window.setWindowFlags(WORKSPACE_FLAGS)
    window.setWindowState(Qt.WindowState.WindowMaximized)
    window.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)


def show_operational_workspace(window):
    configure_operational_workspace(window)
    window.showMaximized()
    window.raise_()
    window.activateWindow()


def enforce_maximized(window):
    if window.isVisible() and not window.isMaximized():
        window.showMaximized()

"""
Runtime Fluent-style theme manager for the PyQt6 application.

The module keeps the existing settings.json persistence contract while making
theme changes instant across open windows. Widgets that need custom refresh
work can register themselves and implement update_theme(theme=None).
"""

from __future__ import annotations

import weakref

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from src import settings_manager


class _ThemeDispatcher(QObject):
    theme_changed = pyqtSignal(str)


dispatcher = _ThemeDispatcher()
_registered_widgets: list[weakref.ReferenceType] = []


def _normalize_theme(theme: str | None) -> str:
    value = (theme or "DARK").upper().strip()
    return value if value in {"LIGHT", "DARK"} else "DARK"


current_theme = _normalize_theme(settings_manager.settings.get("theme", "DARK"))


PALETTE = {
    "DARK": {
        "window": "#212020",
        "mica": "rgba(15, 15, 15, 0.82)",
        "panel": "rgba(26, 26, 26, 0.92)",
        "panelStrong": "rgba(36, 36, 36, 0.88)",
        "field": "rgba(255, 255, 255, 0.055)",
        "fieldHover": "rgba(255, 255, 255, 0.085)",
        "border": "rgba(255, 255, 255, 0.105)",
        "borderStrong": "rgba(255, 255, 255, 0.18)",
        "text": "#f3f3f3",
        "muted": "#aaaeb6",
        "faint": "#737780",
        "accent": "#d8dce2",
        "good": "#73d391",
        "warn": "#dfbd6c",
        "bad": "#e67878",
        "track": "rgba(255, 255, 255, 0.08)",
        "selection": "rgba(216, 220, 226, 0.18)",
    },
    "LIGHT": {
        "window": "#f4f4f6",
        "mica": "rgba(255, 255, 255, 0.78)",
        "panel": "rgba(255, 255, 255, 0.72)",
        "panelStrong": "rgba(255, 255, 255, 0.90)",
        "field": "rgba(0, 0, 0, 0.045)",
        "fieldHover": "rgba(0, 0, 0, 0.075)",
        "border": "rgba(0, 0, 0, 0.105)",
        "borderStrong": "rgba(0, 0, 0, 0.18)",
        "text": "#151619",
        "muted": "#565b64",
        "faint": "#7b8089",
        "accent": "#1e2228",
        "good": "#177245",
        "warn": "#806119",
        "bad": "#a73737",
        "track": "rgba(0, 0, 0, 0.08)",
        "selection": "rgba(30, 34, 40, 0.14)",
    },
}


def palette(theme: str | None = None) -> dict[str, str]:
    return PALETTE[_normalize_theme(theme or current_theme)]


def is_dark(theme: str | None = None) -> bool:
    return _normalize_theme(theme or current_theme) == "DARK"


def _build_stylesheet(theme: str) -> str:
    p = palette(theme)
    return f"""
    QWidget {{
        background: transparent;
        color: {p["text"]};
        font-family: "Segoe UI Variable", "Segoe UI", "Arial";
        font-size: 13px;
        selection-background-color: {p["selection"]};
        selection-color: {p["text"]};
    }}

    QWidget#LiveMonitor {{
        background-color: {p["window"]};
    }}

    QWidget#MicaWindow, QWidget#HistoryWindow, QWidget#SettingsWindow,
    QWidget#ImageViewer, QWidget#MicaContent {{
        background: transparent;
    }}

    QFrame#Panel, QFrame#VideoPanel, QFrame#MetricPanel, QFrame#ControlStrip,
    QFrame#MainPanel {{
        background-color: {p["panel"]};
        border: 1px solid {p["border"]};
        border-radius: 12px;
    }}

    QWidget#MainPanel, QWidget#SettingsPanel, QWidget#HistoryPanel {{
        background-color: {p["panel"]};
        border: 1px solid {p["border"]};
        border-radius: 12px;
    }}

    QDialog, QMessageBox {{
        background-color: {p["panelStrong"]};
        color: {p["text"]};
    }}

    QFrame#PanelStrong, QFrame#PlateReadout {{
        background-color: {p["panelStrong"]};
        border: 1px solid {p["border"]};
        border-radius: 10px;
    }}

    QFrame#Separator {{
        background-color: {p["border"]};
        border: 0px;
        min-height: 1px;
        max-height: 1px;
    }}

    QLabel#SectionTitle {{
        color: {p["text"]};
        font-size: 12px;
        font-weight: 650;
        letter-spacing: 0px;
        background: transparent;
    }}

    QLabel#SectionHint, QLabel#MetricLabel, QLabel#MetaLabel {{
        color: {p["muted"]};
        background: transparent;
    }}

    QLabel#MetricValue, QLabel#MetaValue {{
        color: {p["text"]};
        font-weight: 600;
        background: transparent;
    }}

    QLabel#PlateText {{
        color: {p["text"]};
        font-size: 30px;
        font-weight: 750;
        background: transparent;
    }}

    QLabel#VideoSurface {{
        background-color: #050506;
        color: {p["muted"]};
        border: 1px solid {p["border"]};
        border-radius: 8px;
    }}

    QLabel#StatusPill {{
        padding: 5px 10px;
        border-radius: 10px;
        background-color: {p["field"]};
        border: 1px solid {p["border"]};
        color: {p["text"]};
        font-weight: 600;
    }}
    QLabel#StatusPill[state="good"] {{
        color: {p["good"]};
        border-color: {p["good"]};
    }}
    QLabel#StatusPill[state="warn"] {{
        color: {p["warn"]};
        border-color: {p["warn"]};
    }}
    QLabel#StatusPill[state="bad"] {{
        color: {p["bad"]};
        border-color: {p["bad"]};
    }}
    QLabel#StatusPill[state="idle"] {{
        color: {p["muted"]};
    }}

    QPushButton, QToolButton {{
        background-color: {p["field"]};
        color: {p["text"]};
        border: 1px solid {p["border"]};
        border-radius: 8px;
        padding: 8px 12px;
        font-weight: 600;
    }}
    QPushButton:hover, QToolButton:hover {{
        background-color: {p["fieldHover"]};
        border-color: {p["borderStrong"]};
    }}
    QPushButton:pressed, QToolButton:pressed {{
        background-color: {p["track"]};
    }}
    QPushButton:disabled, QToolButton:disabled {{
        color: {p["faint"]};
        background-color: {p["track"]};
        border-color: {p["border"]};
    }}
    QToolButton#IconButton {{
        min-width: 32px;
        max-width: 32px;
        min-height: 32px;
        max-height: 32px;
        padding: 4px;
        border-radius: 8px;
    }}
    QPushButton#OcrToggle[state="on"] {{
        background-color: rgba(115, 211, 145, 0.20);
        border-color: rgba(115, 211, 145, 0.58);
        color: {p["good"]};
    }}
    QPushButton#OcrToggle[state="on"]:hover {{
        background-color: rgba(115, 211, 145, 0.27);
        border-color: rgba(115, 211, 145, 0.75);
    }}
    QPushButton#OcrToggle[state="off"] {{
        background-color: {p["field"]};
        border-color: {p["border"]};
        color: {p["text"]};
    }}

    QLineEdit, QDateEdit, QComboBox, QTextEdit {{
        background-color: {p["field"]};
        color: {p["text"]};
        border: 1px solid {p["border"]};
        border-radius: 8px;
        padding: 7px 9px;
        min-height: 28px;
    }}
    QLineEdit:focus, QDateEdit:focus, QComboBox:focus, QTextEdit:focus {{
        border-color: {p["borderStrong"]};
        background-color: {p["fieldHover"]};
    }}
    QComboBox::drop-down {{
        border: 0px;
        width: 24px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p["panelStrong"]};
        color: {p["text"]};
        border: 1px solid {p["border"]};
        selection-background-color: {p["selection"]};
        outline: 0px;
    }}

    QProgressBar {{
        min-height: 8px;
        max-height: 8px;
        border: 0px;
        border-radius: 4px;
        background-color: {p["track"]};
        text-align: center;
        color: transparent;
    }}
    QProgressBar::chunk {{
        border-radius: 4px;
        background-color: {p["accent"]};
    }}
    QProgressBar[state="good"]::chunk {{
        background-color: {p["good"]};
    }}
    QProgressBar[state="warn"]::chunk {{
        background-color: {p["warn"]};
    }}
    QProgressBar[state="bad"]::chunk {{
        background-color: {p["bad"]};
    }}

    QTableWidget {{
        background-color: {p["panel"]};
        color: {p["text"]};
        border: 1px solid {p["border"]};
        border-radius: 10px;
        gridline-color: {p["border"]};
        selection-background-color: {p["selection"]};
        alternate-background-color: {p["field"]};
    }}
    QHeaderView::section {{
        background-color: {p["field"]};
        color: {p["muted"]};
        padding: 8px;
        border: 0px;
        border-bottom: 1px solid {p["border"]};
        font-weight: 650;
    }}
    QTableCornerButton::section {{
        background-color: {p["field"]};
        border: 0px;
        border-bottom: 1px solid {p["border"]};
    }}

    QScrollBar:vertical, QScrollBar:horizontal {{
        background: transparent;
        border: 0px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {p["fieldHover"]};
        border-radius: 5px;
        min-height: 28px;
        min-width: 28px;
    }}
    QScrollBar::add-line, QScrollBar::sub-line,
    QScrollBar::add-page, QScrollBar::sub-page {{
        background: transparent;
        border: 0px;
        width: 0px;
        height: 0px;
    }}
    """


LIGHT_THEME = _build_stylesheet("LIGHT")
DARK_THEME = _build_stylesheet("DARK")


def _iter_registered_widgets():
    alive = []
    for ref in _registered_widgets:
        widget = ref()
        if widget is not None:
            alive.append(ref)
            yield widget
    _registered_widgets[:] = alive


def register_widget(widget):
    if widget is None:
        return
    for ref in _registered_widgets:
        if ref() is widget:
            return
    _registered_widgets.append(weakref.ref(widget))


def unregister_widget(widget):
    _registered_widgets[:] = [ref for ref in _registered_widgets if ref() is not widget]


def _apply_window_effects(theme: str):
    app = QApplication.instance()
    if app is None:
        return

    dark = is_dark(theme)
    try:
        from src.win_effects import apply_win11_effects
    except Exception:
        apply_win11_effects = None

    for window in app.topLevelWidgets():
        if not window:
            continue
        if apply_win11_effects is not None:
            try:
                apply_win11_effects(int(window.winId()), dark=dark)
            except Exception:
                pass
        try:
            window.update()
        except Exception:
            pass


def _notify_widgets(theme: str):
    seen = set()
    for widget in _iter_registered_widgets():
        seen.add(id(widget))
        if hasattr(widget, "update_theme"):
            try:
                widget.update_theme(theme)
            except TypeError:
                try:
                    widget.update_theme()
                except Exception:
                    pass
            except Exception:
                pass

    app = QApplication.instance()
    if app is None:
        return

    for widget in app.topLevelWidgets():
        if id(widget) in seen:
            continue
        if hasattr(widget, "update_theme"):
            try:
                widget.update_theme(theme)
            except TypeError:
                try:
                    widget.update_theme()
                except Exception:
                    pass
            except Exception:
                pass


def apply_theme(app=None, theme="DARK", persist=True):
    """
    Apply a theme immediately and broadcast it to every open window.
    Keeps the original public API used by run.py and the settings window.
    """
    global current_theme

    theme = _normalize_theme(theme)
    app = app or QApplication.instance()
    current_theme = theme

    if persist:
        data = dict(settings_manager.settings)
        data["theme"] = theme
        settings_manager.save_settings(data)

    if app is not None:
        app.setStyleSheet(LIGHT_THEME if theme == "LIGHT" else DARK_THEME)

    _apply_window_effects(theme)
    dispatcher.theme_changed.emit(theme)
    _notify_widgets(theme)

    if app is not None:
        app.processEvents()


def get_table_style():
    p = palette()
    return f"""
    QTableWidget {{
        background-color: {p["panel"]};
        color: {p["text"]};
        gridline-color: {p["border"]};
        border: 1px solid {p["border"]};
        border-radius: 10px;
    }}
    QHeaderView::section {{
        background-color: {p["field"]};
        color: {p["muted"]};
        border: 0px;
        border-bottom: 1px solid {p["border"]};
        padding: 8px;
        font-weight: 650;
    }}
    """


def get_widget_style():
    return f"color: {palette()['text']}; background: transparent;"

"""
Material UI themed stylesheet manager with theme change broadcasting.
Now fully integrated with settings.json.
"""

from PyQt5.QtCore import Qt, QObject, pyqtSignal

# NEW: Load & Save JSON Settings
from src.settings_manager import settings, save_settings


# ---------------------------------------------------------
# THEME SIGNAL DISPATCHER
# ---------------------------------------------------------
class _ThemeDispatcher(QObject):
    theme_changed = pyqtSignal(str)   # emits "DARK" or "LIGHT"

dispatcher = _ThemeDispatcher()

# Widgets that want theme updates
_registered_widgets = []


def register_widget(widget):
    """
    Any window or widget that must react to theme changes
    should call:  theme_manager.register_widget(self)

    The widget must have a method: update_theme()
    """
    if widget not in _registered_widgets:
        _registered_widgets.append(widget)


# ---------------------------------------------------------
# CURRENT THEME (Loaded from settings.json)
# ---------------------------------------------------------
current_theme = settings.get("theme", "DARK").upper()


# ---------------------------------------------------------
# MATERIAL LIGHT THEME
# ---------------------------------------------------------
LIGHT_THEME = """
QWidget {
    background: #FAFAFA;
    color: #1A1A1A;
    font-family: "Segoe UI", "Roboto", "Arial";
    font-size: 13px;
}
QPushButton {
    background-color: #FFFFFF;
    color: #1A1A1A;
    border: 1px solid rgba(0,0,0,0.10);
    border-radius: 10px;
    padding: 8px 12px;
}
QPushButton:hover {
    background-color: #F5F5F5;
}
QPushButton:pressed {
    background-color: #E9E9E9;
}
QLineEdit, QDateEdit, QComboBox, QTextEdit {
    background-color: #FFFFFF;
    color: #1A1A1A;
    border: 1px solid rgba(0,0,0,0.12);
    border-radius: 8px;
    padding: 6px;
}
QTableWidget {
    background-color: #FFFFFF;
    color: #1A1A1A;
    gridline-color: rgba(0,0,0,0.12);
    selection-background-color: #E3F2FD;
}
QHeaderView::section {
    background-color: #F1F1F1;
    color: #1A1A1A;
    padding: 8px;
    font-size: 13px;
    border-bottom: 1px solid rgba(0,0,0,0.10);
}
"""


# ---------------------------------------------------------
# MATERIAL DARK THEME
# ---------------------------------------------------------
DARK_THEME = """
QWidget {
    background-color: #121212;
    color: #EEEEEE;
    font-family: "Segoe UI", "Roboto", "Arial";
    font-size: 13px;
}
QPushButton {
    background-color: #1E1E1E;
    color: #EEEEEE;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    padding: 8px 12px;
}
QPushButton:hover {
    background-color: #272727;
}
QPushButton:pressed {
    background-color: #1A1A1A;
}
QLineEdit, QDateEdit, QComboBox, QTextEdit {
    background-color: #1E1E1E;
    color: #EEEEEE;
    border: 1px solid rgba(255,255,255,0.10);
    border-radius: 8px;
    padding: 6px;
}
QTableWidget {
    background-color: #1A1A1A;
    color: #EEEEEE;
    gridline-color: rgba(255,255,255,0.10);
    selection-background-color: rgba(33,150,243,0.25);
}
QHeaderView::section {
    background-color: #242424;
    color: #EEEEEE;
    padding: 8px;
    font-size: 13px;
    border-bottom: 1px solid rgba(255,255,255,0.12);
}
"""


# ---------------------------------------------------------
# APPLY THEME + BROADCAST + SAVE TO JSON
# ---------------------------------------------------------
def apply_theme(app, theme="DARK"):
    """
    Apply dark/light theme, update global theme,
    broadcast signal, update all registered widgets,
    AND persist selection to settings.json.
    """
    global current_theme
    theme = theme.upper()

    if theme not in ("LIGHT", "DARK"):
        theme = "DARK"

    current_theme = theme

    # Save to settings.json
    settings["theme"] = theme
    save_settings(settings)

    # Apply stylesheet
    if theme == "LIGHT":
        app.setStyleSheet(LIGHT_THEME)
    else:
        app.setStyleSheet(DARK_THEME)

    # Notify UI components
    dispatcher.theme_changed.emit(theme)

    for w in _registered_widgets:
        if hasattr(w, "update_theme"):
            try:
                w.update_theme()
            except Exception:
                pass


# ---------------------------------------------------------
# EXTRA HELPERS
# ---------------------------------------------------------
def get_table_style():
    if current_theme == "LIGHT":
        return """
        QHeaderView::section {
            background-color: #F0F0F0;
            color: #1A1A1A;
        }
        QTableWidget {
            background-color: #FFFFFF;
            color: #1A1A1A;
        }
        """
    else:
        return """
        QHeaderView::section {
            background-color: #1F1F1F;
            color: #EEEEEE;
        }
        QTableWidget {
            background-color: #181818;
            color: #EEEEEE;
        }
        """


def get_widget_style():
    return "color: #1A1A1A;" if current_theme == "LIGHT" else "color: #EEEEEE;"

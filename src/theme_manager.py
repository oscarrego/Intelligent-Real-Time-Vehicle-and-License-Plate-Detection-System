# src/theme_manager.py

LIGHT_THEME = """
QWidget {
    background-color: #f0f0f0;
    color: #000000;
    font-family: Segoe UI;
    font-size: 14px;
}

QPushButton {
    background-color: #e0e0e0;
    color: #000000;
    border-radius: 8px;
    padding: 8px;
}

QPushButton:hover {
    background-color: #d0d0d0;
}

QLineEdit, QTableWidget, QTextEdit {
    background-color: #ffffff;
    color: #000000;
    border: 1px solid #cccccc;
    border-radius: 5px;
}
"""

DARK_THEME = """
QWidget {
    background-color: #121212;
    color: #ffffff;
    font-family: Segoe UI;
    font-size: 14px;
}

QPushButton {
    background-color: #1e1e1e;
    color: white;
    border-radius: 8px;
    padding: 8px;
}

QPushButton:hover {
    background-color: #2c2c2c;
}

QLineEdit, QTableWidget, QTextEdit {
    background-color: #1e1e1e;
    color: white;
    border: 1px solid #333333;
    border-radius: 5px;
}
"""

current_theme = "DARK"


def apply_theme(app, theme="DARK"):
    global current_theme

    theme = theme.upper()

    if theme == "LIGHT":
        app.setStyleSheet(LIGHT_THEME)
        current_theme = "LIGHT"
    else:
        app.setStyleSheet(DARK_THEME)
        current_theme = "DARK"

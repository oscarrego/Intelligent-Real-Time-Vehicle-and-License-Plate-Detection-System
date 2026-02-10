# run.py
from PyQt5.QtWidgets import QApplication
from app.login_window import LoginWindow
from src.theme_manager import apply_theme
import sys

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Default theme is DARK
    apply_theme(app, "DARK")

    window = LoginWindow()
    window.show()
    sys.exit(app.exec_())

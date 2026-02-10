# run.py

import sys
from PyQt5.QtWidgets import QApplication
from app.main_window import MainWindow
from src.theme_manager import apply_theme

if __name__ == "__main__":
    app = QApplication(sys.argv)

    apply_theme(app, "DARK")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())

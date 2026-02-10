# run.py

import sys
from PyQt5.QtWidgets import QApplication
from app.main_window import MainWindow
from src.theme_manager import apply_theme
from app.splash_screen import AnimatedSplash

if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_theme(app, "DARK")

    # Animated splash (GIF)
    # Animated splash (GIF)
    splash = AnimatedSplash("assets/splash/retrowave.gif", duration=5000)
    splash.show()


    # Wait until splash closes
    while splash.isVisible():
        app.processEvents()

    # Launch main window
    window = MainWindow()
    window.show()

    sys.exit(app.exec_())

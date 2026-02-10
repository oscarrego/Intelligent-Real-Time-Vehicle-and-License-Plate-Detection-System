# run.py

import sys
import time
import threading

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon

from app.main_window import MainWindow
from app.splash_screen import AnimatedSplash
from src.theme_manager import apply_theme

# Settings System
from src.settings_manager import get_setting

# Loading components
from src.detector import YOLOWrapper
from app.database import DatabaseHelper


# ============================================================
# GLOBAL SHARED OBJECTS
# ============================================================
DETECTOR = None      # Shared YOLO wrapper
DATABASE = None      # Shared DB helper


# ============================================================
# ASYNC YOLO WARM-UP (non-blocking)
# ============================================================
def warm_up_async(detector):
    """
    Run YOLO warm-up in background so UI is never blocked.
    """
    try:
        detector.warm_up()      # method added inside YOLOWrapper
    except Exception as e:
        print("[Warm-Up Error]", e)


# ============================================================
# COMPONENT INITIALIZATION (Splash Controlled)
# ============================================================
def load_components(splash):
    global DETECTOR, DATABASE

    # ----------------------------------------------------
    splash.update_progress(5, "Starting system…")
    time.sleep(1)

    # ----------------------------------------------------
    # 1. Load YOLO Models (fast — warm-up happens async)
    # ----------------------------------------------------
    splash.update_progress(20, "Loading YOLO models…")

    DETECTOR = YOLOWrapper()     # FAST — no warm-up in __init__

    # Start warm-up thread
    threading.Thread(
        target=warm_up_async,
        args=(DETECTOR,),
        daemon=True
    ).start()

    time.sleep(1.2)

    # ----------------------------------------------------
    # 2. Initialize Database
    # ----------------------------------------------------
    splash.update_progress(45, "Initializing database…")
    DATABASE = DatabaseHelper()
    time.sleep(1.0)

    # ----------------------------------------------------
    # 3. Initialize OCR
    # (Uses setting: ocr_enabled)
    # ----------------------------------------------------
    splash.update_progress(70, "Initializing OCR engine…")
    DETECTOR.set_ocr_enabled(get_setting("ocr_enabled"))
    time.sleep(1.0)

    # ----------------------------------------------------
    # 4. Prepare UI
    # ----------------------------------------------------
    splash.update_progress(90, "Preparing user interface…")
    time.sleep(1.0)

    # ----------------------------------------------------
    splash.update_progress(100, "Ready")


# ============================================================
# MAIN ENTRY POINT
# ============================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("assets/icons/app_icon.ico"))

    # --------------------------------------------------------------------
    # Apply theme from settings.json instead of hard-coded DARK
    # --------------------------------------------------------------------
    theme = get_setting("theme", "dark").upper()
    apply_theme(app, theme)

    # Splash screen (15 sec)
    splash = AnimatedSplash(
        "assets/splash/retrowave.gif",
        duration=15000
    )
    splash.setWindowFlags(splash.windowFlags() | Qt.WindowStaysOnTopHint)
    splash.show()

    # Begin loading sequence
    load_components(splash)

    # Keep UI responsive until splash closes
    while splash.isVisible():
        app.processEvents()

    # ----------------------------------------------------
    # Launch Main Window with shared DETECTOR + DATABASE
    # ----------------------------------------------------
    window = MainWindow(
        detector=DETECTOR,
        database=DATABASE
    )
    window.show()

    sys.exit(app.exec_())

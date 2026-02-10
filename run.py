# run.py (PyQt6 version - updated to apply Mica to MainWindow)
import sys
import time
import threading
import platform

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon, QPixmap

from app.main_window import MainWindow
from app.splash_screen import VisionSplash
from src.theme_manager import apply_theme, current_theme
from src.settings_manager import get_setting

# Loading components
from src.detector import YOLOWrapper
from app.database import DatabaseHelper

# Optional windows helper (only present on Windows)
try:
    from src.win32_utils import enable_mica, set_immersive_dark_mode, is_windows  # type: ignore
except Exception:
    # Fallback noop implementations
    def enable_mica(hwnd): return False
    def set_immersive_dark_mode(hwnd, enabled): return False
    def is_windows(): return platform.system().lower() == "windows"


# ============================================================
# ASYNC YOLO WARM-UP (non-blocking)
# ============================================================
def warm_up_async(detector):
    try:
        detector.warm_up()
    except Exception as e:
        print("[Warm-Up Error]", e)


# ============================================================
# COMPONENT INITIALIZATION (Smooth 10-second loading)
# ============================================================
def load_components(splash):
    global DETECTOR, DATABASE

    splash.update_progress(5, "Starting system…")
    time.sleep(1.0)

    splash.update_progress(20, "Loading detection models…")
    DETECTOR = YOLOWrapper()

    threading.Thread(target=warm_up_async, args=(DETECTOR,), daemon=True).start()
    time.sleep(1.0)

    splash.update_progress(45, "Initializing database…")
    DATABASE = DatabaseHelper()
    time.sleep(1.0)

    splash.update_progress(70, "Initializing OCR engine…")
    DETECTOR.set_ocr_enabled(get_setting("ocr_enabled"))
    time.sleep(1.0)

    splash.update_progress(90, "Preparing user interface…")
    time.sleep(1.0)

    splash.update_progress(100, "Ready")


# ============================================================
# MAIN ENTRY POINT
# ============================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("assets/icons/app_icon.ico"))

    theme = get_setting("theme", "dark").upper()
    apply_theme(app, theme)

    # Splash
    splash_bg = QPixmap("assets/splash/retrowave.jpg")
    splash = VisionSplash(bg_image=splash_bg, duration=10000, version="7.1")
    splash.setWindowFlags(splash.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
    splash.show()

    load_components(splash)

    # Keep event loop alive until splash closes
    while splash.isVisible():
        app.processEvents()

    # Launch main window — FIXED: pass actual detector & database
    window = MainWindow(detector=DETECTOR, database=DATABASE)
    window.show()
    window.raise_()
    window.activateWindow()

    # Try to enable Mica only for the main window (Windows 11)
    if is_windows():
        try:
            hwnd = int(window.winId())
            enabled = enable_mica(hwnd)
            set_immersive_dark_mode(hwnd, theme == "DARK")

            if enabled:
                print("[Mica] Enabled on main window")
            else:
                print("[Mica] Could not enable Mica (fallback to normal background)")
        except Exception as e:
            print("[Mica] Exception while enabling Mica:", e)

    exit_code = app.exec()

    try:
        if DATABASE:
            DATABASE.close()
    except:
        pass

    sys.exit(exit_code)

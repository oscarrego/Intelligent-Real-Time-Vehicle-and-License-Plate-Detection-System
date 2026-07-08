# run.py

import platform
import sys
import threading
import time

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QApplication

from app.database import DatabaseHelper
from app.main_window import MainWindow
from app.splash_screen import VisionSplash
from src.app_assets import DEFAULT_SPLASH_MEDIA_PATH, get_splash_media_mode, get_splash_media_path
from src.app_identity import (
    apply_window_icon,
    configure_qt_application_icon,
    set_windows_app_user_model_id,
)
from src.detector import YOLOWrapper
from src.settings_manager import get_setting
from src.theme_manager import apply_theme


DETECTOR = None
DATABASE = None


from src.theme_manager import apply_theme
from src.win_effects import apply_win11_effects 


def warm_up_async(detector):
    try:
        detector.warm_up()
    except Exception as exc:
        print("[Warm-Up Error]", exc)


def process_events_for(app, seconds, interval=0.025):
    """
    Keep splash GIF/video timers alive during staged startup pauses.
    Heavy model construction still runs synchronously for stability, but all
    deliberate startup waits now keep the Qt event loop breathing.
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(min(interval, max(0.0, deadline - time.monotonic())))


def load_components(splash, app):
    global DETECTOR, DATABASE

    splash.update_progress(5, "Starting system")
    process_events_for(app, 1.2)

    splash.update_progress(15, "Preparing runtime environment")
    process_events_for(app, 1.3)

    splash.update_progress(30, "Loading detection models")
    app.processEvents()
    DETECTOR = YOLOWrapper()

    threading.Thread(
        target=warm_up_async,
        args=(DETECTOR,),
        daemon=True,
    ).start()
    process_events_for(app, 2.0)

    splash.update_progress(45, "Initializing vision engine")
    process_events_for(app, 1.4)

    splash.update_progress(60, "Configuring OCR pipeline")
    app.processEvents()
    DETECTOR.set_ocr_enabled(get_setting("ocr_enabled"))
    process_events_for(app, 1.4)

    splash.update_progress(75, "Warming up inference")
    process_events_for(app, 1.5)

    splash.update_progress(90, "Connecting to data services")
    app.processEvents()
    DATABASE = DatabaseHelper()
    process_events_for(app, 1.3)

    splash.update_progress(100, "Finalizing startup")
    app.processEvents()


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    # Windows taskbar identity must be registered before QApplication/windows.
    set_windows_app_user_model_id()

    app = QApplication(sys.argv)
    configure_qt_application_icon(app)

    theme = get_setting("theme", "dark").upper()
    apply_theme(app, theme)

    # Splash media is selected from settings.json:
    # splash_media_path can point to image/GIF/video; splash_media_mode can be
    # auto, image, gif, or video. Swap the file later without touching code.
    splash_media_path = get_splash_media_path()
    fallback_bg = QPixmap(str(DEFAULT_SPLASH_MEDIA_PATH))
    if fallback_bg.isNull():
        fallback_bg = QPixmap(str(splash_media_path))

    splash = VisionSplash(
        bg_image=fallback_bg,
        media_path=splash_media_path,
        media_mode=get_splash_media_mode(),
        duration=15000,
        version="0.7",
    )
    apply_window_icon(splash)

    splash.setWindowFlags(
        splash.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
    )
    splash.show()
    app.processEvents()

    load_components(splash, app)

    while splash.isVisible():
        app.processEvents()

    window = MainWindow(
        detector=DETECTOR,
        database=DATABASE,
    )
    apply_window_icon(window)
    window.show()
    window.raise_()
    window.activateWindow()

    if platform.system().lower() == "windows":
        try:
            hwnd = int(window.winId())

            apply_win11_effects(
                hwnd,
                dark=(theme == "DARK"),
                mica_alt=False
            )

            print("[Mica] Native Windows 11 effect applied")

        except Exception as exc:
            print("[Mica Error]", exc)
        
    exit_code = app.exec()

    try:
        if DATABASE:
            DATABASE.close()
    except Exception:
        pass

    sys.exit(exit_code)

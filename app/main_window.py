# app/main_window.py

import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget,
    QMessageBox
)
from PyQt5.QtCore import Qt, QSize

from app.detect_window import DetectWindow
from app.history_window import HistoryWindow
from src import theme_manager
from src.config import BASE_DIR
from src.svg_icon import load_svg_tinted   # THEME-AWARE SVG LOADER


# -----------------------------------------------------------
ICONS_DIR = BASE_DIR / "assets" / "icons"
ICON_SIZE = 20
# -----------------------------------------------------------


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Vehicle Detection System")
        self.setGeometry(400, 200, 600, 480)

        self.detect_window = None
        self.history_window = None

        # Buttons
        self.start_btn = QPushButton(" Start Detection")
        self.snapshot_btn = QPushButton(" Open Snapshots")
        self.history_btn = QPushButton(" View Plate History")
        self.theme_btn = QPushButton("")  # Text updated by theme

        for btn in (
            self.start_btn,
            self.snapshot_btn,
            self.history_btn,
            self.theme_btn,
        ):
            btn.setMinimumHeight(48)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIconSize(QSize(ICON_SIZE, ICON_SIZE))

        # Button Actions
        self.start_btn.clicked.connect(self.open_detection_window)
        self.snapshot_btn.clicked.connect(self.open_snapshots)
        self.history_btn.clicked.connect(self.open_history)
        self.theme_btn.clicked.connect(self.toggle_theme)

        self.initUI()

        # -----------------------------------------------------------
        # CENTER WINDOW ON SCREEN
        # -----------------------------------------------------------
        self.center_window()

        # Register for theme updates
        try:
            if hasattr(theme_manager, "dispatcher"):
                theme_manager.dispatcher.theme_changed.connect(self.reload_icons_for_theme)
        except Exception:
            pass

        # Initial icon load
        self.reload_icons_for_theme()

    # -----------------------------------------------------------
    def center_window(self):
        """Center the main window on the screen."""
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    # -----------------------------------------------------------
    def initUI(self):
        layout = QVBoxLayout()

        for btn in (
            self.start_btn,
            self.snapshot_btn,
            self.history_btn,
            self.theme_btn,
        ):
            layout.addWidget(btn)

        layout.setContentsMargins(70, 40, 70, 40)
        layout.setSpacing(16)

        container = QWidget()
        container.setLayout(layout)

        self.setCentralWidget(container)

    # -----------------------------------------------------------
    def reload_icons_for_theme(self):
        """Reload icons based on current theme."""
        color = "#000000" if theme_manager.current_theme == "LIGHT" else "#FFFFFF"

        play_icon = ICONS_DIR / "play-circle.svg"
        camera_icon = ICONS_DIR / "camera.svg"
        history_icon = ICONS_DIR / "history.svg"
        sun_icon = ICONS_DIR / "sun.svg"
        moon_icon = ICONS_DIR / "moon.svg"

        # Load icons safely
        try: self.start_btn.setIcon(load_svg_tinted(play_icon, ICON_SIZE, color))
        except: pass

        try: self.snapshot_btn.setIcon(load_svg_tinted(camera_icon, ICON_SIZE, color))
        except: pass

        try: self.history_btn.setIcon(load_svg_tinted(history_icon, ICON_SIZE, color))
        except: pass

        # Theme button
        try:
            if theme_manager.current_theme == "DARK":
                self.theme_btn.setText(" Light Mode")
                self.theme_btn.setIcon(load_svg_tinted(sun_icon, ICON_SIZE, color))
            else:
                self.theme_btn.setText(" Dark Mode")
                self.theme_btn.setIcon(load_svg_tinted(moon_icon, ICON_SIZE, color))
        except:
            pass

        # Update DetectWindow icons if open
        if self.detect_window is not None and hasattr(self.detect_window, "update_icons"):
            self.detect_window.update_icons()

        # Update HistoryWindow icons if open
        if self.history_window is not None and hasattr(self.history_window, "update_icons"):
            self.history_window.update_icons()

    # -----------------------------------------------------------
    def toggle_theme(self):
        """Switch between light/dark mode."""
        app = QApplication.instance()

        if theme_manager.current_theme == "DARK":
            theme_manager.apply_theme(app, "LIGHT")
        else:
            theme_manager.apply_theme(app, "DARK")

        self.reload_icons_for_theme()

    # -----------------------------------------------------------
    def open_detection_window(self):
        """Open the detection window safely without duplicates."""

        # If already exists, reopen it normally
        if self.detect_window is not None:
            self.detect_window.show()
            self.detect_window.raise_()
            self.detect_window.activateWindow()
            self.detect_window.update_icons()
            return

        # Create new instance
        self.detect_window = DetectWindow()

        # When closed → reset reference
        self.detect_window.destroyed.connect(self.on_detect_window_closed)

        self.detect_window.show()
        self.detect_window.raise_()
        self.detect_window.activateWindow()

    def on_detect_window_closed(self):
        """Called when DetectWindow is destroyed."""
        self.detect_window = None

    # -----------------------------------------------------------
    def open_history(self):
        """Open history window (always new for safe refresh)."""
        self.history_window = HistoryWindow()
        self.history_window.show()

    # -----------------------------------------------------------
    def open_snapshots(self):
        snapshot_dir = BASE_DIR / "snapshots"

        if not snapshot_dir.exists():
            QMessageBox.warning(self, "Not Found", "Snapshots folder not found!")
            return

        try:
            os.startfile(str(snapshot_dir))
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open folder:\n{e}")


# -----------------------------------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    theme_manager.apply_theme(app, "DARK")

    win = MainWindow()
    win.show()

    sys.exit(app.exec_())

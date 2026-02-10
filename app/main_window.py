# app/main_window.py (PyQt6 - Mica Enabled Main Window)

import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget,
    QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QSize

from app.detect_window import DetectWindow
from app.history_window import HistoryWindow
from app.settings_window import SettingsWindow

from src.windows_mica import apply_mica   # <<< REQUIRED FOR MICA
from src import theme_manager
from src.config import (
    BASE_DIR,
    VEHICLE_MODEL_PATH,
    PLATE_MODEL_PATH
)
from src.svg_icon import load_svg_tinted

# -----------------------------------------------------------
ICONS_DIR = BASE_DIR / "assets" / "icons"
ICON_SIZE = 20
# -----------------------------------------------------------


class MainWindow(QMainWindow):

    def __init__(self, detector=None, database=None):
        super().__init__()

        self.detector = detector
        self.database = database

        self.setWindowTitle("Control Center")
        self.setGeometry(400, 200, 600, 500)

        # Fixed window size
        self.setFixedSize(600, 500)
        # Keep native Windows title bar (Mica applies to non-client area)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowMaximizeButtonHint)

        self.detect_window = None
        self.history_window = None
        self.settings_window = None

        # ---------------------------------------------------
        # BUTTONS
        # ---------------------------------------------------
        self.start_btn = QPushButton(" Launch Analyzer")
        self.snapshot_btn = QPushButton(" Open Media Vault")
        self.history_btn = QPushButton(" Analytics & Records")
        self.settings_btn = QPushButton(" Settings")

        for btn in (
            self.start_btn,
            self.snapshot_btn,
            self.history_btn,
            self.settings_btn,
        ):
            btn.setMinimumHeight(48)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
            btn.setFixedWidth(350)

        # Button actions
        self.start_btn.clicked.connect(self.open_detection_window)
        self.snapshot_btn.clicked.connect(self.open_snapshots)
        self.history_btn.clicked.connect(self.open_history)
        self.settings_btn.clicked.connect(self.open_settings)

        self.initUI()
        self.center_window()

        # Theme dispatcher
        try:
            if hasattr(theme_manager, "dispatcher"):
                theme_manager.dispatcher.theme_changed.connect(self.reload_icons_for_theme)
        except Exception:
            pass

        # Initial icon load
        self.reload_icons_for_theme()

    # -----------------------------------------------------------
    def showEvent(self, event):
        """
        APPLY MICA AFTER WINDOW IS CREATED AND VISIBLE
        """
        super().showEvent(event)

        hwnd = int(self.winId())

        apply_mica(
            hwnd,
            dark_mode=(theme_manager.current_theme == "DARK"),
            mica_alt=False
        )

    # -----------------------------------------------------------
    def center_window(self):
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
            self.settings_btn,
        ):
            layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        layout.setContentsMargins(70, 40, 70, 40)
        layout.setSpacing(16)

        # -----------------------------------------------
        # TRANSLUCENT MAIN CONTAINER (Mica shows behind)
        # -----------------------------------------------
        container = QWidget()
        container.setLayout(layout)

        if theme_manager.current_theme == "LIGHT":
            # Light theme → White translucent
            container.setStyleSheet("""
                background-color: rgba(255,255,255,0.72);
                border-radius: 12px;
            """)
        else:
            # Dark theme → Dark translucent
            container.setStyleSheet("""
                background-color: rgba(25,25,25,0.55);
                border-radius: 12px;
            """)

        # Wrapper adds padding around main card
        wrapper = QWidget()
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(12, 12, 12, 12)
        wrapper_layout.addWidget(container)
        wrapper.setStyleSheet("background: transparent;")

        self.setCentralWidget(wrapper)

    # -----------------------------------------------------------
    def reload_icons_for_theme(self):
        color = "#000000" if theme_manager.current_theme == "LIGHT" else "#FFFFFF"

        icons = {
            self.start_btn: "play-circle.svg",
            self.snapshot_btn: "camera.svg",
            self.history_btn: "history.svg",
            self.settings_btn: "settings.svg",
        }

        for btn, fname in icons.items():
            try:
                btn.setIcon(load_svg_tinted(ICONS_DIR / fname, ICON_SIZE, color))
            except:
                pass

        # Refresh child windows' icons
        for win in (self.detect_window, self.history_window):
            if win and hasattr(win, "update_icons"):
                win.update_icons()

    # -----------------------------------------------------------
    def verify_models_exist(self):
        missing = []
        if not VEHICLE_MODEL_PATH.exists():
            missing.append(("Vehicle Model", VEHICLE_MODEL_PATH))
        if not PLATE_MODEL_PATH.exists():
            missing.append(("Plate Model", PLATE_MODEL_PATH))

        if not missing:
            return True

        msg = "The following required model files are missing:\n\n"
        for name, p in missing:
            msg += f"• {name}: {p}\n"

        msg += "\nSelect an option:"

        reply = QMessageBox.question(
            self,
            "Missing Model File",
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes
        )

        if reply == QMessageBox.StandardButton.Yes:
            fname, _ = QFileDialog.getOpenFileName(
                self,
                "Select Model File",
                str(BASE_DIR),
                "Model files (*.pt)"
            )
            if fname:
                QMessageBox.information(self, "Saved", "Update model path in Settings.")
                return False

        if reply == QMessageBox.StandardButton.No:
            self.open_settings()
            return False

        return False

    # -----------------------------------------------------------
    def open_detection_window(self):
        if not self.verify_models_exist():
            return

        if self.detect_window is not None:
            self.detect_window.show()
            self.detect_window.raise_()
            self.detect_window.activateWindow()
            return

        self.detect_window = DetectWindow(detector=self.detector, database=self.database)
        self.detect_window.destroyed.connect(self.on_detect_window_closed)

        self.detect_window.show()
        self.detect_window.raise_()
        self.detect_window.activateWindow()

    def on_detect_window_closed(self):
        self.detect_window = None

    # -----------------------------------------------------------
    def open_history(self):
        self.history_window = HistoryWindow(database=self.database)
        self.history_window.show()

    # -----------------------------------------------------------
    def open_settings(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow()
            self.settings_window.destroyed.connect(self.on_settings_closed)

        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def on_settings_closed(self):
        self.settings_window = None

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
    def closeEvent(self, event):
        try:
            if self.detect_window:
                self.detect_window.close()

            if self.history_window:
                self.history_window.close()

            if self.settings_window:
                self.settings_window.close()

            if self.database:
                self.database.close()

        except:
            pass

        super().closeEvent(event)


# -----------------------------------------------------------
# Local Test Mode
# -----------------------------------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    theme_manager.apply_theme(app, "DARK")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

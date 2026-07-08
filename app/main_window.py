# app/main_window.py

import os
import sys

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.detect_window import DetectWindow
from app.history_window import HistoryWindow
from app.settings_window import SettingsWindow
from src import theme_manager
from src.app_identity import apply_window_icon
from src import config
from src.icon_loader import load_icon
from src.window_utils import apply_mica_effect, prepare_mica_window


ICON_SIZE = 20


class MainWindow(QMainWindow):
    def __init__(self, detector=None, database=None):
        super().__init__()

        prepare_mica_window(self, "MicaWindow")
        apply_window_icon(self)
        self.detector = detector
        self.database = database

        self.setWindowTitle("Sentinel | Control Center. Version 0.7 Beta (C) 2025")
        self.setGeometry(400, 200, 600, 500)
        self.setFixedSize(600, 500)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.CustomizeWindowHint
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        self.detect_window = None
        self.history_window = None
        self.settings_window = None
        self._closing = False

        self.start_btn = QPushButton("Launch Analyzer")
        self.snapshot_btn = QPushButton("Open Media Vault")
        self.history_btn = QPushButton("Analytics & Records")
        self.settings_btn = QPushButton("Settings")
        self.exit_btn = QPushButton("Close App")

        for btn in (
            self.start_btn,
            self.snapshot_btn,
            self.history_btn,
            self.settings_btn,
            self.exit_btn,
        ):
            btn.setMinimumHeight(48)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
            btn.setFixedWidth(350)

        self.start_btn.clicked.connect(self.open_detection_window)
        self.snapshot_btn.clicked.connect(self.open_snapshots)
        self.history_btn.clicked.connect(self.open_history)
        self.settings_btn.clicked.connect(self.open_settings)
        self.exit_btn.clicked.connect(self.confirm_exit)

        self.initUI()
        self.center_window()
        theme_manager.register_widget(self)

        try:
            theme_manager.dispatcher.theme_changed.connect(self.update_theme)
        except Exception:
            pass

        self.update_theme()

    def showEvent(self, event):
        super().showEvent(event)
        apply_mica_effect(self)

    def center_window(self):
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(70, 40, 70, 40)
        layout.setSpacing(16)

        for btn in (
            self.start_btn,
            self.snapshot_btn,
            self.history_btn,
            self.settings_btn,
            self.exit_btn,
        ):
            layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        container = QWidget()
        container.setObjectName("MainPanel")
        container.setLayout(layout)
        self.button_panel = container

        wrapper = QWidget()
        wrapper.setObjectName("MicaContent")
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(12, 12, 12, 12)
        wrapper_layout.addWidget(container)

        self.setCentralWidget(wrapper)

    def reload_icons_for_theme(self):
        icons = {
            self.start_btn: "play-circle",
            self.snapshot_btn: "camera",
            self.history_btn: "history",
            self.settings_btn: "settings",
            self.exit_btn: "exit",
        }

        for btn, name in icons.items():
            try:
                btn.setIcon(load_icon(name, QSize(ICON_SIZE, ICON_SIZE)))
            except Exception:
                pass

        for win in (self.detect_window, self.history_window, self.settings_window):
            if win and hasattr(win, "update_icons"):
                win.update_icons()

    def update_theme(self, *_):
        self.reload_icons_for_theme()
        apply_mica_effect(self)

    def confirm_exit(self):
        reply = QMessageBox.question(
            self,
            "Exit Application",
            "Are you sure you want to close Sentinel?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            QApplication.quit()

    def verify_models_exist(self):
        missing = []
        if not config.VEHICLE_MODEL_PATH.exists():
            missing.append(("Vehicle Model", config.VEHICLE_MODEL_PATH))
        if not config.PLATE_MODEL_PATH.exists():
            missing.append(("Plate Model", config.PLATE_MODEL_PATH))

        if not missing:
            return True

        msg = "The following required model files are missing:\n\n"
        for name, path in missing:
            msg += f"- {name}: {path}\n"

        reply = QMessageBox.question(
            self,
            "Missing Model File",
            msg,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes,
        )

        if reply == QMessageBox.StandardButton.Yes:
            QFileDialog.getOpenFileName(
                self,
                "Select Model File",
                str(config.BASE_DIR),
                "Model files (*.pt)",
            )
            return False

        if reply == QMessageBox.StandardButton.No:
            self.open_settings()
            return False

        return False

    def open_detection_window(self):
        if not self.verify_models_exist():
            return

        if self.detect_window:
            self.hide()
            self.detect_window.show_workspace()
            return

        self.detect_window = DetectWindow(detector=self.detector, database=self.database)
        self.detect_window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.detect_window.destroyed.connect(self.on_operational_window_closed)
        if self.settings_window:
            self.settings_window.close()
        self.hide()
        self.detect_window.show_workspace()

    def on_operational_window_closed(self):
        self.detect_window = None
        self.history_window = None
        if not self._closing and not QApplication.instance().closingDown():
            self.show()
            self.raise_()
            self.activateWindow()

    def open_history(self):
        if self.history_window:
            self.hide()
            self.history_window.show_workspace()
            return

        self.history_window = HistoryWindow(database=self.database)
        self.history_window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.history_window.destroyed.connect(self.on_operational_window_closed)
        if self.settings_window:
            self.settings_window.close()
        self.hide()
        self.history_window.show_workspace()

    def open_settings(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow()
            self.settings_window.destroyed.connect(self.on_settings_closed)

        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def on_settings_closed(self):
        self.settings_window = None

    def open_snapshots(self):
        snapshot_dir = config.BASE_DIR / "snapshots"

        if not snapshot_dir.exists():
            QMessageBox.warning(self, "Not Found", "Snapshots folder not found.")
            return

        try:
            os.startfile(str(snapshot_dir))
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Failed to open folder:\n{exc}")

    def closeEvent(self, event):
        self._closing = True
        try:
            if self.detect_window:
                self.detect_window.close()
            if self.history_window:
                self.history_window.close()
            if self.settings_window:
                self.settings_window.close()
            if self.database:
                self.database.close()
        except Exception:
            pass

        theme_manager.unregister_widget(self)
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    theme_manager.apply_theme(app, "DARK")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

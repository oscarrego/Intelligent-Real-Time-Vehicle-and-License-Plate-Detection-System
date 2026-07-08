# app/settings_window.py

import os
from pathlib import Path

from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src import theme_manager
from src.app_identity import apply_window_icon
from src.config import MODELS_DIR
from src.icon_loader import load_icon
from src import settings_manager
from src.settings_manager import load_settings
from src.window_utils import apply_mica_effect, prepare_mica_window


class SettingsWindow(QWidget):
    ICON_SIZE = QSize(20, 20)

    def __init__(self, parent=None):
        super().__init__(parent)

        prepare_mica_window(self, "SettingsWindow")
        apply_window_icon(self)
        self.setWindowTitle("Application Settings")
        self.setGeometry(450, 250, 560, 360)

        self.settings = load_settings()
        self._loading = True

        self.init_ui()
        self.load_settings_into_ui()
        self._loading = False
        self.update_icons()
        self.update_theme()
        theme_manager.register_widget(self)

    def init_ui(self):
        root = QVBoxLayout()
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(0)

        panel = QWidget()
        panel.setObjectName("SettingsPanel")
        layout = QVBoxLayout(panel)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 22, 24, 22)
        root.addWidget(panel)

        cam_row = QHBoxLayout()
        cam_label = QLabel("Camera URL:")
        self.camera_input = QLineEdit()
        cam_row.addWidget(cam_label)
        cam_row.addWidget(self.camera_input)
        layout.addLayout(cam_row)

        theme_row = QHBoxLayout()
        theme_label = QLabel("Theme:")
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["LIGHT", "DARK"])
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        theme_row.addWidget(theme_label)
        theme_row.addWidget(self.theme_combo)
        layout.addLayout(theme_row)

        fps_row = QHBoxLayout()
        fps_label = QLabel("Target FPS:")
        self.fps_input = QLineEdit()
        fps_row.addWidget(fps_label)
        fps_row.addWidget(self.fps_input)
        layout.addLayout(fps_row)

        v_row = QHBoxLayout()
        v_label = QLabel("Vehicle Model:")
        self.vehicle_model_input = QLineEdit()
        self.browse_vehicle_btn = QPushButton("Browse")
        self.browse_vehicle_btn.setIconSize(self.ICON_SIZE)
        self.browse_vehicle_btn.clicked.connect(self.browse_vehicle)
        v_row.addWidget(v_label)
        v_row.addWidget(self.vehicle_model_input)
        v_row.addWidget(self.browse_vehicle_btn)
        layout.addLayout(v_row)

        p_row = QHBoxLayout()
        p_label = QLabel("Plate Model:")
        self.plate_model_input = QLineEdit()
        self.browse_plate_btn = QPushButton("Browse")
        self.browse_plate_btn.setIconSize(self.ICON_SIZE)
        self.browse_plate_btn.clicked.connect(self.browse_plate)
        p_row.addWidget(p_label)
        p_row.addWidget(self.plate_model_input)
        p_row.addWidget(self.browse_plate_btn)
        layout.addLayout(p_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.save_btn = QPushButton("Save")
        self.save_btn.setIconSize(self.ICON_SIZE)
        self.save_btn.clicked.connect(self.save_settings)
        self.close_btn = QPushButton("Close")
        self.close_btn.setIconSize(self.ICON_SIZE)
        self.close_btn.clicked.connect(self.close)
        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.close_btn)
        layout.addLayout(btn_row)

        self.setLayout(root)

    def update_theme(self, theme=None):
        apply_mica_effect(self)
        self.update_icons()

    def update_icons(self):
        try:
            self.browse_vehicle_btn.setIcon(load_icon("folder-open", self.ICON_SIZE))
            self.browse_plate_btn.setIcon(load_icon("folder-open", self.ICON_SIZE))
            self.save_btn.setIcon(load_icon("save", self.ICON_SIZE))
            self.close_btn.setIcon(load_icon("x", self.ICON_SIZE))
        except Exception:
            pass

    def on_theme_changed(self, theme):
        if self._loading:
            return
        theme_manager.apply_theme(QApplication.instance(), theme)

    def showEvent(self, event):
        super().showEvent(event)
        apply_mica_effect(self)

    def load_settings_into_ui(self):
        settings = self.settings
        self.camera_input.setText(str(settings.get("camera_url", "")))
        self.fps_input.setText(str(settings.get("target_fps", 20)))

        theme = str(settings.get("theme", "DARK")).upper()
        if theme in ["LIGHT", "DARK"]:
            self.theme_combo.setCurrentText(theme)

        self.vehicle_model_input.setText(str(settings.get("vehicle_model_path", "")))
        self.plate_model_input.setText(str(settings.get("plate_model_path", "")))

    def browse_vehicle(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Vehicle Model",
            str(MODELS_DIR),
            "Model Files (*.pt)",
        )
        if path:
            self.vehicle_model_input.setText(path)

    def browse_plate(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Plate Model",
            str(MODELS_DIR),
            "Model Files (*.pt)",
        )
        if path:
            self.plate_model_input.setText(path)

    def resolve_model_path(self, path_str):
        path = Path(path_str)
        if path.is_absolute():
            return path
        return MODELS_DIR / path

    def validate_model_path(self, path_str):
        full_path = self.resolve_model_path(path_str)
        if not full_path.exists():
            QMessageBox.warning(
                self,
                "Invalid Model Path",
                f"File does not exist:\n{full_path}",
            )
            return False
        return True

    def save_settings(self):
        try:
            fps = int(self.fps_input.text())
            if fps < 1 or fps > 60:
                raise ValueError
        except Exception:
            QMessageBox.warning(self, "Invalid FPS", "FPS must be 1-60.")
            return

        v_path = self.vehicle_model_input.text().strip()
        p_path = self.plate_model_input.text().strip()

        if not self.validate_model_path(v_path):
            return
        if not self.validate_model_path(p_path):
            return

        v_abs = self.resolve_model_path(v_path)
        p_abs = self.resolve_model_path(p_path)

        if str(v_abs).startswith(str(MODELS_DIR)):
            v_path = os.path.relpath(v_abs, MODELS_DIR)
        if str(p_abs).startswith(str(MODELS_DIR)):
            p_path = os.path.relpath(p_abs, MODELS_DIR)

        data = dict(load_settings())
        data.update(
            {
                "camera_url": self.camera_input.text().strip(),
                "theme": self.theme_combo.currentText().upper(),
                "target_fps": fps,
                "vehicle_model_path": v_path,
                "plate_model_path": p_path,
            }
        )

        settings_manager.save_settings(data)
        theme_manager.apply_theme(QApplication.instance(), data["theme"], persist=False)

        QMessageBox.information(
            self,
            "Saved",
            "Settings saved successfully.\nTheme changes are active now.",
        )

        self.close()

    def closeEvent(self, event):
        theme_manager.unregister_widget(self)
        super().closeEvent(event)

# app/settings_window.py (PyQt6 version)

import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QVBoxLayout, QHBoxLayout,
    QPushButton, QMessageBox, QFileDialog, QComboBox
)
from PyQt6.QtCore import Qt

from src.settings_manager import load_settings, save_settings
from src.config import BASE_DIR, MODELS_DIR


class SettingsWindow(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Application Settings")
        self.setGeometry(450, 250, 480, 300)

        # ------------------------------------------------------
        # APPLY WINDOWS 11 MICA + ROUNDED CORNERS + TITLEBAR
        # ------------------------------------------------------
        try:
            from src.win_effects import apply_win11_effects
            from src.settings_manager import get_setting

            theme = get_setting("theme", "dark").upper()
            apply_win11_effects(int(self.winId()), dark=(theme == "DARK"))
        except:
            pass

        # Load settings.json
        self.settings = load_settings()

        self.init_ui()
        self.load_settings_into_ui()

    # -------------------------------------------------------------
    # UI SETUP
    # -------------------------------------------------------------
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(14)
        layout.setContentsMargins(25, 20, 25, 20)

        # Camera URL
        cam_row = QHBoxLayout()
        cam_label = QLabel("Camera URL:")
        self.camera_input = QLineEdit()
        cam_row.addWidget(cam_label)
        cam_row.addWidget(self.camera_input)
        layout.addLayout(cam_row)

        # Theme dropdown
        theme_row = QHBoxLayout()
        theme_label = QLabel("Theme:")
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["LIGHT", "DARK"])
        theme_row.addWidget(theme_label)
        theme_row.addWidget(self.theme_combo)
        layout.addLayout(theme_row)

        # FPS
        fps_row = QHBoxLayout()
        fps_label = QLabel("Target FPS:")
        self.fps_input = QLineEdit()
        fps_row.addWidget(fps_label)
        fps_row.addWidget(self.fps_input)
        layout.addLayout(fps_row)

        # Vehicle model path
        v_row = QHBoxLayout()
        v_label = QLabel("Vehicle Model:")
        self.vehicle_model_input = QLineEdit()
        browse_v = QPushButton("Browse")
        browse_v.clicked.connect(self.browse_vehicle)
        v_row.addWidget(v_label)
        v_row.addWidget(self.vehicle_model_input)
        v_row.addWidget(browse_v)
        layout.addLayout(v_row)

        # Plate model path
        p_row = QHBoxLayout()
        p_label = QLabel("Plate Model:")
        self.plate_model_input = QLineEdit()
        browse_p = QPushButton("Browse")
        browse_p.clicked.connect(self.browse_plate)
        p_row.addWidget(p_label)
        p_row.addWidget(self.plate_model_input)
        p_row.addWidget(browse_p)
        layout.addLayout(p_row)

        # Buttons
        btn_row = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)
        self.setLayout(layout)

    # -------------------------------------------------------------
    def load_settings_into_ui(self):
        s = self.settings

        self.camera_input.setText(s.get("camera_url", ""))
        self.fps_input.setText(str(s.get("target_fps", 20)))

        theme = s.get("theme", "DARK").upper()
        if theme in ["LIGHT", "DARK"]:
            self.theme_combo.setCurrentText(theme)

        self.vehicle_model_input.setText(s.get("vehicle_model_path", ""))
        self.plate_model_input.setText(s.get("plate_model_path", ""))

    # -------------------------------------------------------------
    # MODEL BROWSING
    # -------------------------------------------------------------
    def browse_vehicle(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Vehicle Model",
            str(MODELS_DIR),
            "Model Files (*.pt)"
        )
        if path:
            self.vehicle_model_input.setText(path)

    def browse_plate(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Plate Model",
            str(MODELS_DIR),
            "Model Files (*.pt)"
        )
        if path:
            self.plate_model_input.setText(path)

    # -------------------------------------------------------------
    # PATH RESOLUTION
    # -------------------------------------------------------------
    def resolve_model_path(self, path_str):
        """Return an absolute path for validation."""
        p = Path(path_str)

        if p.is_absolute():
            return p

        return MODELS_DIR / p

    def validate_model_path(self, path_str):
        """Check if model file exists after resolving relative path."""
        full_path = self.resolve_model_path(path_str)

        if not full_path.exists():
            QMessageBox.warning(
                self,
                "Invalid Model Path",
                f"File does not exist:\n{full_path}"
            )
            return False

        return True

    # -------------------------------------------------------------
    # SAVE SETTINGS
    # -------------------------------------------------------------
    def save_settings(self):
        # Validate FPS
        try:
            fps = int(self.fps_input.text())
            if fps < 1 or fps > 60:
                raise ValueError
        except:
            QMessageBox.warning(self, "Invalid FPS", "FPS must be 1–60.")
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

        data = {
            "camera_url": self.camera_input.text().strip(),
            "theme": self.theme_combo.currentText().upper(),
            "target_fps": fps,
            "vehicle_model_path": v_path,
            "plate_model_path": p_path,
        }

        save_settings(data)

        QMessageBox.information(
            self,
            "Saved",
            "Settings saved successfully.\nRestart required."
        )

        self.close()

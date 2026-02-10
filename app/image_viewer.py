# app/image_viewer.py (PyQt6 version)

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QSizePolicy
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
import os


class ImageViewer(QWidget):
    """
    Simple image viewer that shows a large image with a close button.
    Designed to be opened as a standalone window from HistoryWindow.
    """

    def __init__(self, image_path: str, title: str = "Image Viewer"):
        super().__init__()
        self.setWindowTitle(title)
        self.setMinimumSize(600, 400)
        self.image_path = image_path

        # ---------------------------------------------------------
        # APPLY WINDOWS 11 EFFECTS (Mica + rounded corners + title)
        # ---------------------------------------------------------
        try:
            from src.win_effects import apply_win11_effects
            from src.settings_manager import get_setting

            theme = get_setting("theme", "dark").upper()
            apply_win11_effects(int(self.winId()), dark=(theme == "DARK"))
        except:
            pass

        layout = QVBoxLayout(self)

        # Image display
        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # Load image
        if image_path and os.path.exists(image_path):
            pix = QPixmap(image_path)
            self.img_label.setPixmap(
                pix.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )
        else:
            self.img_label.setText("Image not found")

        layout.addWidget(self.img_label)

        # Buttons
        btn_layout = QHBoxLayout()
        self.close_btn = QPushButton("Close")
        self.fit_btn = QPushButton("Fit")
        btn_layout.addStretch()
        btn_layout.addWidget(self.fit_btn)
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)

        self.close_btn.clicked.connect(self.close)
        self.fit_btn.clicked.connect(self.fit_image)

    # ---------------------------------------------------------
    def fit_image(self):
        """Resize the displayed image to fit current window."""
        if self.image_path and os.path.exists(self.image_path):
            pix = QPixmap(self.image_path)
            self.img_label.setPixmap(
                pix.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )

    # ---------------------------------------------------------
    def resizeEvent(self, event):
        """Ensure the image resizes dynamically with the window."""
        super().resizeEvent(event)
        if self.image_path and os.path.exists(self.image_path):
            pix = QPixmap(self.image_path)
            self.img_label.setPixmap(
                pix.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )

# app/image_viewer.py (PyQt6 version)

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QSizePolicy
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, QSize
import os

from src import theme_manager
from src.app_identity import apply_window_icon
from src.icon_loader import load_icon
from src.window_utils import apply_mica_effect, prepare_mica_window


class ImageViewer(QWidget):
    """
    Simple image viewer that shows a large image with a close button.
    Designed to be opened as a standalone window from HistoryWindow.
    """

    def __init__(self, image_path: str, title: str = "Image Viewer"):
        super().__init__()
        prepare_mica_window(self, "ImageViewer")
        apply_window_icon(self)
        self.setWindowTitle(title)
        self.setMinimumSize(600, 400)
        self.image_path = image_path
        self._pixmap = QPixmap(image_path) if image_path and os.path.exists(image_path) else None

        layout = QVBoxLayout(self)

        # Image display
        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # Load image
        if self._pixmap is not None and not self._pixmap.isNull():
            self.img_label.setPixmap(
                self._pixmap.scaled(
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
        self.close_btn.setIconSize(QSize(20, 20))
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)
        self.close_btn.clicked.connect(self.close)
        theme_manager.register_widget(self)
        self.update_theme()

    # ---------------------------------------------------------
    def update_theme(self, *_):
        apply_mica_effect(self)
        try:
            self.close_btn.setIcon(load_icon("x", QSize(20, 20)))
        except Exception:
            pass

    # ---------------------------------------------------------
    def fit_image(self):
        """Resize the displayed image to fit current window."""
        if self._pixmap is not None and not self._pixmap.isNull():
            self.img_label.setPixmap(
                self._pixmap.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )

    # ---------------------------------------------------------
    def resizeEvent(self, event):
        """Ensure the image resizes dynamically with the window."""
        super().resizeEvent(event)
        self.fit_image()

    # ---------------------------------------------------------
    def closeEvent(self, event):
        theme_manager.unregister_widget(self)
        super().closeEvent(event)

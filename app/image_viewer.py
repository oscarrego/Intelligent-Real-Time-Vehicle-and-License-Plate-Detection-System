# app/image_viewer.py

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QSizePolicy
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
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

        layout = QVBoxLayout(self)
        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignCenter)
        self.img_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # load image
        if image_path and os.path.exists(image_path):
            pix = QPixmap(image_path)
            self.img_label.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.img_label.setText("Image not found")

        layout.addWidget(self.img_label)

        btn_layout = QHBoxLayout()
        self.close_btn = QPushButton("Close")
        self.fit_btn = QPushButton("Fit")
        btn_layout.addStretch()
        btn_layout.addWidget(self.fit_btn)
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)

        self.close_btn.clicked.connect(self.close)
        self.fit_btn.clicked.connect(self.fit_image)

    def fit_image(self):
        if self.image_path and os.path.exists(self.image_path):
            pix = QPixmap(self.image_path)
            self.img_label.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        # Ensure image rescales when window resizes
        super().resizeEvent(event)
        if self.image_path and os.path.exists(self.image_path):
            pix = QPixmap(self.image_path)
            self.img_label.setPixmap(pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

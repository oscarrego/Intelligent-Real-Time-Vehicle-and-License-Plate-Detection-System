# app/splash_screen.py (PyQt6 version)

import os
# Force Qt to render true font sizes (prevents auto-downscaling)
os.environ["QT_FONT_DPI"] = "96"
os.environ["QT_SCALE_FACTOR"] = "1"

from PyQt6.QtWidgets import (
    QWidget, QLabel, QProgressBar, QGraphicsDropShadowEffect
)
from PyQt6.QtGui import (
    QPixmap, QFont, QColor, QPainter, QLinearGradient
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSlot
)


class VisionSplash(QWidget):
    def __init__(self, bg_image: QPixmap, duration=5000, version="7.1"):
        super().__init__()

        print(">>> VisionSplash LOADED <<<")

        self.setFixedSize(1280, 550)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.SplashScreen |
            Qt.WindowType.WindowStaysOnTopHint
        )

        self.bg_image = bg_image
        self.version = version

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # --------------------------------------------------------
        # STATUS TEXT
        # --------------------------------------------------------
        self.status_label = QLabel("Starting system…", self)
        self.status_label.setFont(QFont("Segoe UI", 12))
        self.status_label.setStyleSheet("color: #DDDDDD;")
        self.status_label.move(90, 420)

        # --------------------------------------------------------
        # PROGRESS BAR
        # --------------------------------------------------------
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(360)
        self.progress_bar.move(90, 450)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: rgba(255,255,255,0.2);
                border: 1px solid rgba(255,255,255,0.25);
                color: white;
                height: 14px;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #00BFFF;
                border-radius: 4px;
            }
        """)

        # --------------------------------------------------------
        # COPYRIGHT FOOTER
        # --------------------------------------------------------
        self.footer = QLabel("© 2025 Desync. Developed by Oscar. All rights reserved.", self)
        self.footer.setFont(QFont("Segoe UI", 10))
        self.footer.setStyleSheet("color: #AAAAAA;")
        self.footer.move(90, 480)

        # --------------------------------------------------------
        # AUTO-CLOSE TIMER
        # --------------------------------------------------------
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.close)
        self.timer.start(duration)

    # --------------------------------------------------------
    # CUSTOM PAINT EVENT
    # --------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)

        # Background image (scaled)
        pix = self.bg_image.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation
        )
        painter.drawPixmap(0, 0, pix)

        # LEFT GRADIENT
        grad = QLinearGradient(0, 0, 600, 0)
        grad.setColorAt(0, QColor(0, 0, 0, 230))
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        painter.fillRect(0, 0, 600, self.height(), grad)

        # Right watermark text
        painter.setPen(QColor(255, 255, 255, 110))
        painter.setFont(QFont("Segoe UI", 22))
        painter.drawText(
            self.width() - 300,
            self.height() - 40,
            "Blackmagic Vision"
        )

    # --------------------------------------------------------
    # PROGRESS UPDATER
    # --------------------------------------------------------
    @pyqtSlot(int, str)
    def update_progress(self, value, text):
        self.progress_bar.setValue(value)
        self.status_label.setText(text)
        if value >= 100:
            self.close()

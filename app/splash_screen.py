# app/splash_screen.py

from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QProgressBar
from PyQt5.QtGui import QMovie, QFont, QColor, QPalette
from PyQt5.QtCore import Qt, QTimer, pyqtSlot


class AnimatedSplash(QWidget):
    def __init__(self, gif_path, duration=5000):
        super().__init__()

        self.setFixedSize(520, 350)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.SplashScreen |
            Qt.WindowStaysOnTopHint
        )

        # Dark background
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#121212"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 20, 0, 20)
        layout.setSpacing(8)

        # --------------------------------------------------
        # GIF Animation
        # --------------------------------------------------
        self.gif_label = QLabel()
        self.gif_label.setAlignment(Qt.AlignCenter)

        movie = QMovie(gif_path)
        self.gif_label.setMovie(movie)
        movie.start()

        layout.addWidget(self.gif_label)

        # --------------------------------------------------
        # Title
        # --------------------------------------------------
        self.title = QLabel("Ocean Drive")
        self.title.setFont(QFont("Segoe UI", 22, QFont.Bold))
        self.title.setStyleSheet("color: white;")
        self.title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title)

        # --------------------------------------------------
        # Copyright
        # --------------------------------------------------
        self.copyright = QLabel("© 2025 Oscar")
        self.copyright.setFont(QFont("Segoe UI", 11))
        self.copyright.setStyleSheet("color: white;")
        self.copyright.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.copyright)

        # --------------------------------------------------
        # Loading Text (Changes during boot)
        # --------------------------------------------------
        self.status_label = QLabel("Starting…")
        self.status_label.setFont(QFont("Segoe UI", 11))
        self.status_label.setStyleSheet("color: white;")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        # --------------------------------------------------
        # Progress Bar
        # --------------------------------------------------
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(360)
        self.progress_bar.setAlignment(Qt.AlignCenter)

        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #222;
                border: 1px solid #555;
                color: white;
                height: 14px;
                text-align: center;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                background-color: #00bfff;
                border-radius: 3px;
            }
        """)

        # Center align the progress bar
        bar_container = QWidget()
        bar_layout = QVBoxLayout(bar_container)
        bar_layout.addWidget(self.progress_bar, alignment=Qt.AlignCenter)
        bar_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(bar_container)

        # Auto-close failsafe
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.force_close)
        self.timer.start(duration)

    # --------------------------------------------------
    # Called from run.py — Updates Splash Progress
    # --------------------------------------------------
    @pyqtSlot(int, str)
    def update_progress(self, value, text):
        self.progress_bar.setValue(value)
        self.status_label.setText(text)

        if value >= 100:
            self.close()

    # --------------------------------------------------
    # Failsafe close after duration
    # --------------------------------------------------
    def force_close(self):
        self.close()

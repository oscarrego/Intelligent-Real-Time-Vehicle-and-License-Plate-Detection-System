from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt5.QtGui import QMovie, QFont, QColor, QPalette
from PyQt5.QtCore import Qt, QTimer


class AnimatedSplash(QWidget):
    def __init__(self, gif_path, duration=5000):
        super().__init__()

        self.setFixedSize(520, 320)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.SplashScreen)

        # Dark background
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#121212"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 20, 0, 10)

        # -------------------------
        # GIF Animation
        # -------------------------
        self.gif_label = QLabel()
        self.gif_label.setAlignment(Qt.AlignCenter)

        movie = QMovie(gif_path)
        movie.setScaledSize(self.gif_label.size())
        self.gif_label.setMovie(movie)
        movie.start()

        layout.addWidget(self.gif_label)

        # -------------------------
        # Title
        # -------------------------
        title = QLabel("Ocean Drive")
        title.setFont(QFont("Segoe UI", 22, QFont.Bold))
        title.setStyleSheet("color: white;")
        title.setAlignment(Qt.AlignCenter)

        # -------------------------
        # Copyright
        # -------------------------
        copyright = QLabel("© 2025 Oscar")
        copyright.setFont(QFont("Segoe UI", 11))
        copyright.setStyleSheet("color: white;")
        copyright.setAlignment(Qt.AlignCenter)

        # -------------------------
        # Loading Text
        # -------------------------
        loading = QLabel("Starting…")
        loading.setFont(QFont("Segoe UI", 11))
        loading.setStyleSheet("color: white;")
        loading.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(copyright)
        layout.addWidget(loading)

        # Auto-close timer
        QTimer.singleShot(duration, self.close)

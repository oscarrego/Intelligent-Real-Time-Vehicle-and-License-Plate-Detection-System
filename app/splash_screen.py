# app/splash_screen.py

import os
from pathlib import Path

# Force Qt to render true font sizes (prevents auto-downscaling)
os.environ["QT_FONT_DPI"] = "96"
os.environ["QT_SCALE_FACTOR"] = "1"

import cv2
from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QColor, QFont, QImage, QLinearGradient, QMovie, QPainter, QPixmap
from PyQt6.QtWidgets import QLabel, QProgressBar, QWidget

from src.app_identity import apply_window_icon


STATIC_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
GIF_EXTS = {".gif"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".wmv"}


def _cover_pixmap(source: QPixmap, target_size: QSize) -> QPixmap:
    """Scale and crop media like a cinematic cover background."""
    if source.isNull() or not target_size.isValid():
        return QPixmap()

    scaled = source.scaled(
        target_size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )

    x = max(0, (scaled.width() - target_size.width()) // 2)
    y = max(0, (scaled.height() - target_size.height()) // 2)
    return scaled.copy(x, y, target_size.width(), target_size.height())


class SplashMediaLayer(QLabel):
    """
    Animation-capable splash background.

    How to switch media later:
    - Set splash_media_path in settings.json to a jpg/png/webp, gif, or mp4 file.
    - Leave splash_media_mode as "auto", or force "image", "gif", or "video".

    GIF support uses QMovie and paints each decoded frame into this QLabel.
    Video support intentionally uses OpenCV + QTimer instead of Qt Multimedia so
    startup stays lightweight, silent, and independent of multimedia codecs.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #050506;")

        self._mode = "image"
        self._fallback_pixmap = QPixmap()
        self._current_pixmap = QPixmap()
        self._movie = None
        self._video = None

        self._video_timer = QTimer(self)
        self._video_timer.timeout.connect(self._read_video_frame)

    def load_media(self, media_path=None, fallback_pixmap=None, media_mode="auto"):
        """Load static image, GIF, or video splash media with safe fallback."""
        self.stop_media()
        self._fallback_pixmap = fallback_pixmap or QPixmap()

        path = Path(str(media_path)) if media_path else None
        requested_mode = (media_mode or "auto").lower().strip()

        try:
            if path and path.exists():
                detected_mode = self._detect_mode(path, requested_mode)
                if detected_mode == "gif" and self._load_gif(path):
                    return
                if detected_mode == "video" and self._load_video(path):
                    return
                if detected_mode == "image" and self._load_static(path):
                    return
        except Exception:
            pass

        # Static fallback preserves the original splash behavior exactly.
        if not self._fallback_pixmap.isNull():
            self._mode = "image"
            self._set_pixmap_cover(self._fallback_pixmap)

    def stop_media(self):
        """Stop GIF/video timers before changing media or closing the splash."""
        if self._movie is not None:
            try:
                self._movie.stop()
            except Exception:
                pass
            self._movie = None

        self._video_timer.stop()
        if self._video is not None:
            try:
                self._video.release()
            except Exception:
                pass
            self._video = None

    def _detect_mode(self, path: Path, requested_mode: str) -> str:
        if requested_mode in {"image", "gif", "video"}:
            return requested_mode

        suffix = path.suffix.lower()
        if suffix in GIF_EXTS:
            return "gif"
        if suffix in VIDEO_EXTS:
            return "video"
        return "image"

    def _load_static(self, path: Path) -> bool:
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            return False
        self._mode = "image"
        self._set_pixmap_cover(pixmap)
        return True

    def _load_gif(self, path: Path) -> bool:
        movie = QMovie(str(path))
        if not movie.isValid():
            return False

        self._mode = "gif"
        self._movie = movie
        movie.setCacheMode(QMovie.CacheMode.CacheAll)
        movie.frameChanged.connect(self._show_gif_frame)
        movie.start()
        self._show_gif_frame()
        return True

    def _show_gif_frame(self, *_):
        if self._movie is None:
            return
        frame = self._movie.currentPixmap()
        if not frame.isNull():
            self._set_pixmap_cover(frame)

    def _load_video(self, path: Path) -> bool:
        video = cv2.VideoCapture(str(path))
        if not video.isOpened():
            return False

        self._mode = "video"
        self._video = video
        fps = video.get(cv2.CAP_PROP_FPS) or 24.0
        interval_ms = max(16, min(50, int(1000 / max(1.0, fps))))
        self._video_timer.start(interval_ms)
        self._read_video_frame()
        return True

    def _read_video_frame(self):
        if self._video is None:
            return

        ok, frame = self._video.read()
        if not ok:
            self._video.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._video.read()
            if not ok:
                return

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        image = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
        self._set_pixmap_cover(QPixmap.fromImage(image))

    def _set_pixmap_cover(self, pixmap: QPixmap):
        self._current_pixmap = pixmap
        covered = _cover_pixmap(pixmap, self.size())
        if not covered.isNull():
            self.setPixmap(covered)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._current_pixmap.isNull():
            self._set_pixmap_cover(self._current_pixmap)

    def closeEvent(self, event):
        self.stop_media()
        super().closeEvent(event)


class SplashOverlay(QWidget):
    """Transparent overlay for the Fluent dark panel and Sentinel watermark."""

    def __init__(self, version="0.7", parent=None):
        super().__init__(parent)
        self.version = version
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        grad = QLinearGradient(0, 0, 600, 0)
        grad.setColorAt(0, QColor(0, 0, 0, 230))
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        painter.fillRect(0, 0, 600, self.height(), grad)

        painter.setFont(QFont("Segoe UI", 30))
        rect = self.rect().adjusted(0, 0, -60, -30)

# Black border/shadow
        painter.setPen(QColor(0, 0, 0, 180))

        shadow_rect = rect.adjusted(1, 1, 1, 1)

        painter.drawText(
            shadow_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
            "Sentinel",
        )

        # Main gray text
        painter.setPen(QColor(0, 0, 0, 255))

        painter.drawText(
            rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
            "Sentinel",
        )


class VisionSplash(QWidget):
    def __init__(
        self,
        bg_image: QPixmap | None = None,
        duration=5000,
        version="0.7",
        media_path=None,
        media_mode="auto",
    ):
        super().__init__()

        self.setObjectName("VisionSplash")
        self.setFixedSize(1280, 550)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.SplashScreen
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        apply_window_icon(self)

        self.version = version

        # Background media loads here. Static images preserve the previous
        # splash behavior; GIF/video paths add animated startup support.
        self.media_layer = SplashMediaLayer(self)
        self.overlay = SplashOverlay(version=version, parent=self)
        self.media_layer.load_media(
            media_path=media_path,
            fallback_pixmap=bg_image or QPixmap(),
            media_mode=media_mode,
        )

        self.status_label = QLabel("Starting system...", self)
        self.status_label.setFont(QFont("Segoe UI", 12))
        self.status_label.setStyleSheet("color: #DDDDDD; background: transparent;")
        self.status_label.setFixedWidth(420)
        self.status_label.setFixedHeight(28)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.status_label.move(90, 410)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(360)
        self.progress_bar.setFixedHeight(14)
        self.progress_bar.move(90, 450)
        self.progress_bar.setTextVisible(False)

        self._grad_offset = 0.0
        self._update_bar_style()

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._animate_gradient)
        self.anim_timer.start(40)

        self.footer_title = QLabel(f"v{self.version} Beta", self)
        self.footer_title.setFont(QFont("Segoe UI", 9))
        self.footer_title.setStyleSheet("color: #9A9A9A; background: transparent;")
        self.footer_title.move(90, 480)

        self.footer_author = QLabel("Developed by Oscar (C) 2025", self)
        self.footer_author.setFont(QFont("Segoe UI", 9))
        self.footer_author.setStyleSheet("color: #9A9A9A; background: transparent;")
        self.footer_author.move(90, 498)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.close)
        self.timer.start(duration)

        self._position_layers()
        self._raise_foreground()

    def _position_layers(self):
        self.media_layer.setGeometry(self.rect())
        self.overlay.setGeometry(self.rect())

    def _raise_foreground(self):
        self.media_layer.lower()
        self.overlay.raise_()
        for widget in (
            self.status_label,
            self.progress_bar,
            self.footer_title,
            self.footer_author,
        ):
            widget.raise_()

    def _update_bar_style(self):
        offset = self._grad_offset
        self.progress_bar.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: rgba(255,255,255,0.18);
                border: 1px solid rgba(255,255,255,0.25);
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                border-radius: 4px;
                background: qlineargradient(
                    x1:{offset}, y1:0, x2:{offset + 0.6}, y2:0,
                    stop:0 rgba(210,216,225,120),
                    stop:0.5 rgba(245,247,250,245),
                    stop:1 rgba(210,216,225,120)
                );
            }}
            """
        )

    def _animate_gradient(self):
        self._grad_offset += 0.02
        if self._grad_offset > 1:
            self._grad_offset = 0
        self._update_bar_style()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_layers()
        self._raise_foreground()

    @pyqtSlot(int, str)
    def update_progress(self, value, text):
        self.progress_bar.setValue(value)
        self.status_label.setText(text)
        if value >= 100:
            self.close()

    def closeEvent(self, event):
        self.media_layer.stop_media()
        super().closeEvent(event)

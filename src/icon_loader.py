# src/icon_loader.py

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

from src import theme_manager


ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"
_ICON_CACHE: dict[tuple[str, int, int, str], QIcon] = {}


def _get_icon_path(name: str) -> Path:
    stem = name.rsplit(".", 1)[0]
    for ext in ("svg", "png", "jpg", "ico"):
        path = ICONS_DIR / f"{stem}.{ext}"
        if path.exists():
            return path
    raise FileNotFoundError(f"Icon not found: {name} in {ICONS_DIR}")


def _theme_color() -> str:
    return "#1e2228" if theme_manager.current_theme == "LIGHT" else "#f3f3f3"


def clear_icon_cache():
    _ICON_CACHE.clear()


def _tint_pixmap(src: QPixmap, size: QSize, color: str) -> QPixmap:
    mask = QPixmap(size)
    mask.fill(QColor(0, 0, 0, 0))

    painter = QPainter(mask)
    painter.drawPixmap(0, 0, src.scaled(size))
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(mask.rect(), QColor(color))
    painter.end()

    return mask


def load_icon(name: str, size: QSize = QSize(22, 22), color: str | None = None) -> QIcon:
    tint = color or _theme_color()
    cache_key = (name, size.width(), size.height(), tint)
    cached = _ICON_CACHE.get(cache_key)
    if cached is not None:
        return cached

    path = _get_icon_path(name)

    if path.suffix.lower() == ".svg":
        base = QPixmap(size)
        base.fill(QColor(0, 0, 0, 0))
        painter = QPainter(base)
        try:
            QSvgRenderer(str(path)).render(painter)
        finally:
            painter.end()
        icon = QIcon(_tint_pixmap(base, size, tint))
    else:
        base = QPixmap(str(path))
        icon = QIcon(_tint_pixmap(base, size, tint))

    _ICON_CACHE[cache_key] = icon
    return icon

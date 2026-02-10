# src/icon_loader.py (PyQt6, corrected tint logic)

from pathlib import Path

from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt6.QtCore import QSize
from PyQt6.QtSvg import QSvgRenderer     # CORRECT IMPORT FOR PYQT6

from src.theme_manager import current_theme


ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


# -----------------------------------------------------------
# Locate icon file
# -----------------------------------------------------------
def _get_icon_path(name: str) -> Path:
    """Return actual icon path by trying svg → png → jpg → ico."""
    for ext in ("svg", "png", "jpg", "ico"):
        p = ICONS_DIR / f"{name}.{ext}"
        if p.exists():
            return p
    raise FileNotFoundError(f"Icon not found: {name} in {ICONS_DIR}")


# -----------------------------------------------------------
# CORRECT THEME COLOR
# -----------------------------------------------------------
def _theme_color() -> str:
    """
    Return tint based on theme.
    Dark mode → white icons.
    Light mode → black icons.
    """
    theme = (current_theme or "").upper().strip()

    if theme == "LIGHT":
        return "#000000"   # black icons for light mode
    return "#FFFFFF"       # white icons for dark mode


# -----------------------------------------------------------
# ICON LOADER WITH CORRECT TINTING
# -----------------------------------------------------------
def load_icon(name: str, size: QSize = QSize(22, 22)) -> QIcon:
    color = _theme_color()
    path = _get_icon_path(name)

    # -------------------------------------------------------
    # NON-SVG (PNG/JPG/ICO)
    # -------------------------------------------------------
    if path.suffix.lower() != ".svg":
        src = QPixmap(str(path)).scaled(size.width(), size.height())

        # Step 1: Convert source to a pure white mask
        white_mask = QPixmap(src.size())
        white_mask.fill(QColor(0, 0, 0, 0))

        mp = QPainter(white_mask)
        mp.drawPixmap(0, 0, src)
        mp.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        mp.fillRect(white_mask.rect(), QColor("#FFFFFF"))
        mp.end()

        # Step 2: Tint the white mask
        tinted = QPixmap(size)
        tinted.fill(QColor(0, 0, 0, 0))

        p = QPainter(tinted)
        p.drawPixmap(0, 0, white_mask)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p.fillRect(tinted.rect(), QColor(color))
        p.end()

        return QIcon(tinted)

    # -------------------------------------------------------
    # SVG CASE
    # -------------------------------------------------------
    pix = QPixmap(size)
    pix.fill(QColor(0, 0, 0, 0))

    painter = QPainter(pix)
    try:
        svg = QSvgRenderer(str(path))
        svg.render(painter)
        painter.end()

        # Convert SVG to pure white mask
        white_mask = QPixmap(size)
        white_mask.fill(QColor(0, 0, 0, 0))

        mp = QPainter(white_mask)
        mp.drawPixmap(0, 0, pix)
        mp.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        mp.fillRect(white_mask.rect(), QColor("#FFFFFF"))
        mp.end()

        # Tint the mask
        tinted = QPixmap(size)
        tinted.fill(QColor(0, 0, 0, 0))

        p2 = QPainter(tinted)
        p2.drawPixmap(0, 0, white_mask)
        p2.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p2.fillRect(tinted.rect(), QColor(color))
        p2.end()

        return QIcon(tinted)

    except Exception:
        try:
            painter.end()
        except:
            pass
        return QIcon(str(path))

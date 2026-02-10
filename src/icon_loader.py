# src/icon_loader.py
from pathlib import Path
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt5.QtCore import QSize

try:
    from PyQt5.QtSvg import QSvgRenderer
    _HAS_SVG = True
except Exception:
    _HAS_SVG = False

from src.theme_manager import current_theme   # <<< IMPORTANT


ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


def _get_icon_path(name: str) -> Path:
    """Return actual icon path by trying svg → png → jpg → ico."""
    for ext in ("svg", "png", "jpg", "ico"):
        p = ICONS_DIR / f"{name}.{ext}"
        if p.exists():
            return p
    raise FileNotFoundError(f"Icon not found: {name} in {ICONS_DIR}")


def _theme_color() -> str:
    """Return the tint color based on current theme."""
    return "#000000" if current_theme == "LIGHT" else "#FFFFFF"


def load_icon(name: str, size: QSize = QSize(22, 22)) -> QIcon:
    """
    Load an icon automatically tinted for the current theme.
    No need to pass the color manually anymore.
    """
    color = _theme_color()   # <<< AUTO THEME-BASED COLOR

    path = _get_icon_path(name)

    # Simple non-svg case
    if path.suffix.lower() != ".svg":
        # Rasterize and tint
        src = QPixmap(str(path)).scaled(size.width(), size.height())
        if color is None:
            return QIcon(src)

        # Apply tint
        tinted = QPixmap(size)
        tinted.fill(QColor(0, 0, 0, 0))
        p = QPainter(tinted)
        p.drawPixmap(0, 0, src)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(tinted.rect(), QColor(color))
        p.end()
        return QIcon(tinted)

    # SVG case
    pix = QPixmap(size)
    pix.fill(QColor(0, 0, 0, 0))

    painter = QPainter(pix)
    try:
        if _HAS_SVG:
            svg = QSvgRenderer(str(path))
            svg.render(painter)
            painter.end()

            # Tint SVG
            tinted = QPixmap(size)
            tinted.fill(QColor(0, 0, 0, 0))
            p2 = QPainter(tinted)
            p2.drawPixmap(0, 0, pix)
            p2.setCompositionMode(QPainter.CompositionMode_SourceIn)
            p2.fillRect(tinted.rect(), QColor(color))
            p2.end()
            return QIcon(tinted)
        else:
            painter.end()
            return QIcon(str(path))

    except Exception:
        try:
            painter.end()
        except:
            pass
        return QIcon(str(path))

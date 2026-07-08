"""
Central application asset paths.

Replace splash media or the application icon by changing settings.json:
- app_icon_path:      "assets/icons/app_icon.ico"
- splash_media_path:  "assets/splash/introt1.mp4"
- splash_media_mode:  "auto"  # auto, image, gif, or video

Paths may be absolute, project-relative, or relative to assets/.
"""

from __future__ import annotations

from pathlib import Path

from src.settings_manager import get_setting


import sys

# Support PyInstaller frozen state
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(sys._MEIPASS).resolve()
else:
    BASE_DIR = Path(__file__).resolve().parents[1]
    BUNDLE_DIR = BASE_DIR

ASSETS_DIR = BUNDLE_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
SPLASH_DIR = ASSETS_DIR / "splash"

DEFAULT_APP_ICON_PATH = ICONS_DIR / "app_icon.ico"
DEFAULT_SPLASH_MEDIA_PATH = SPLASH_DIR / "introt1.mp4"


def resolve_asset_path(value: str | Path | None, fallback: Path, extra_dirs=()) -> Path:
    """Resolve an overridable asset path without requiring code changes."""
    if value:
        raw = Path(str(value))
        # Candidates: absolute, local (next to exe), or bundled
        candidates = [raw] if raw.is_absolute() else [BASE_DIR / raw, BUNDLE_DIR / "assets" / raw]
        candidates.extend(Path(folder) / raw for folder in extra_dirs if not raw.is_absolute())
        for candidate in candidates:
            if candidate.exists():
                return candidate
    return fallback


def get_app_icon_path() -> Path:
    """Return the icon used by QApplication, windows, title bars, and taskbar."""
    return resolve_asset_path(
        get_setting("app_icon_path", None),
        DEFAULT_APP_ICON_PATH,
        extra_dirs=(ICONS_DIR,),
    )


def get_splash_media_path() -> Path:
    """Return the configured splash image/GIF/video path."""
    return resolve_asset_path(
        get_setting("splash_media_path", None),
        DEFAULT_SPLASH_MEDIA_PATH,
        extra_dirs=(SPLASH_DIR,),
    )


def get_splash_media_mode() -> str:
    """Return auto/image/gif/video; auto detects the mode from file extension."""
    mode = str(get_setting("splash_media_mode", "auto")).lower().strip()
    return mode if mode in {"auto", "image", "gif", "video"} else "auto"

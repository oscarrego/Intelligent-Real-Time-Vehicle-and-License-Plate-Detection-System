import json
import os
from pathlib import Path


import sys

# Support PyInstaller frozen state
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parents[1]

SETTINGS_FILE = BASE_DIR / "settings.json"

DEFAULT_SETTINGS = {
    "camera_url": "http://192.168.137.46:4747/video",
    "theme": "DARK",
    "target_fps": 20,
    "ocr_enabled": True,
    "vehicle_model_path": "vehicle_yolov8s_best_v2.pt",
    "plate_model_path": "customlpr.pt",
    "ocr_confidence": 0.5,
    "max_vehicle_det": 15,
    "conf_threshold": 0.25,
    "iou_threshold": 0.45,
    "infer_size": 640,
    "app_icon_path": "assets/icons/app_icon.ico",
    "app_user_model_id": "Oscar.Sentinel.RealtimeALPR",
    "splash_media_path": "assets/splash/introt1.mp4",
    "splash_media_mode": "auto",
}

settings = {}
_listeners = []
_saving = False


def _with_defaults(data: dict | None) -> dict:
    merged = dict(DEFAULT_SETTINGS)
    if data:
        merged.update(data)
    return merged


def _replace_runtime_settings(data: dict):
    """Mutate the shared dict in place so imported references never go stale."""
    settings.clear()
    settings.update(_with_defaults(data))
    return settings


def register_settings_listener(callback):
    if callback not in _listeners:
        _listeners.append(callback)


def unregister_settings_listener(callback):
    try:
        _listeners.remove(callback)
    except ValueError:
        pass


def _notify_settings_changed():
    for callback in list(_listeners):
        try:
            callback(settings)
        except Exception:
            pass


def save_settings(data: dict, notify: bool = True):
    """
    Persist settings and immediately update the in-memory settings dict.
    This is the central save path used by SettingsWindow, theme switching,
    and runtime config synchronization.
    """
    global _saving

    _replace_runtime_settings(data)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4)

    if notify and not _saving:
        _saving = True
        try:
            _notify_settings_changed()
        finally:
            _saving = False

    return settings


def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        return save_settings(DEFAULT_SETTINGS, notify=False)

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)

        merged = _replace_runtime_settings(loaded)
        if any(key not in loaded for key in DEFAULT_SETTINGS):
            save_settings(merged, notify=False)
        return settings

    except Exception:
        return save_settings(DEFAULT_SETTINGS, notify=False)


def get_setting(key: str, default=None):
    return settings.get(key, default)


def set_setting(key: str, value, notify: bool = True):
    data = dict(settings)
    data[key] = value
    return save_settings(data, notify=notify)


def update_settings(changes: dict, notify: bool = True):
    data = dict(settings)
    data.update(changes)
    return save_settings(data, notify=notify)


settings = load_settings()

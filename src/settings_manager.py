import json
import os
from pathlib import Path

SETTINGS_FILE = Path(__file__).resolve().parents[1] / "settings.json"

DEFAULT_SETTINGS = {
    "camera_url": "http://xxx.xxx.xx.xxx:xxxx/video",
    "theme": "DARK",
    "target_fps": 20,
    "ocr_enabled": True,

    "vehicle_model_path": "vehicle_yolov8s_best_v2.pt",
    "plate_model_path": "license_plate_recognition_v1.pt",

    "ocr_confidence": 0.5,
    "max_vehicle_det": 15,
    "conf_threshold": 0.25,
    "iou_threshold": 0.45,
    "infer_size": 640
}

settings = {}

# ---------------------------------------------------------
# SAVE TO JSON
# ---------------------------------------------------------
def save_settings(data: dict):
    global settings
    settings = data
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4)

# ---------------------------------------------------------
# LOAD JSON OR CREATE DEFAULT
# ---------------------------------------------------------
def load_settings():
    global settings

    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            settings = json.load(f)

        return settings

    except Exception:
        # Corrupted file → reset
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS

# ---------------------------------------------------------
# PROPERTY GETTER
# ---------------------------------------------------------
def get_setting(key: str, default=None):
    return settings.get(key, default)

# ---------------------------------------------------------
# PROPERTY SETTER
# ---------------------------------------------------------
def set_setting(key: str, value):
    settings[key] = value
    save_settings(settings)

# ---------------------------------------------------------
# LOAD ON IMPORT
# ---------------------------------------------------------
settings = load_settings()

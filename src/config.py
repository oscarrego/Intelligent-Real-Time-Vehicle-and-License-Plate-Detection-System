"""
Central configuration layer for project paths and dynamic runtime settings.

Runtime values are refreshed whenever settings_manager saves changes. Code that
imports src.config can read DEFAULT_CAMERA_URL, TARGET_FPS, model paths, and
thresholds after a settings save without restarting the app.
"""

from pathlib import Path

import torch

from src import settings_manager


import sys

# Support PyInstaller frozen state
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(sys._MEIPASS).resolve()
else:
    BASE_DIR = Path(__file__).resolve().parents[1]
    BUNDLE_DIR = BASE_DIR

APP_DIR = BUNDLE_DIR / "app"
SRC_DIR = BUNDLE_DIR / "src"
MODELS_DIR = BASE_DIR / "models"
SNAPSHOT_DIR = BASE_DIR / "snapshots"
DETECTIONS_DB = BASE_DIR / "detections.db"


def resolve_model_path(path_from_settings: str, fallback: str):
    if not path_from_settings:
        path_from_settings = fallback

    path = Path(path_from_settings)
    if path.is_absolute():
        return path

    # Try local directory first (external models folder)
    candidate = MODELS_DIR / path
    if candidate.exists():
        return candidate

    # Fallback to bundled directory
    candidate_bundle = BUNDLE_DIR / "models" / path
    if candidate_bundle.exists():
        return candidate_bundle

    return candidate


DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
VEHICLE_MODEL_PATH = MODELS_DIR / "vehicle_yolov8s_best_v2.pt"
PLATE_MODEL_PATH = MODELS_DIR / "customlpr.pt"
DEFAULT_CAMERA_URL = settings_manager.DEFAULT_SETTINGS["camera_url"]
INFER_SIZE = 640
CONF_THRESHOLD = 0.25
IOU_THRESHOLD = 0.45
MAX_VEHICLE_DET = 20
TARGET_FPS = 20
TIMER_INTERVAL_MS = 50
OCR_ENABLED = False
OCR_CONF_THRESHOLD = 0.50
OCR_MIN_W = 30
OCR_MIN_H = 12
OCR_PREPROCESS = {
    "grayscale": True,
    "contrast": True,
    "sharpen": False,
    "resize_scale": 2.0,
}


def refresh_from_settings(runtime_settings=None):
    """Synchronize config.py globals from settings_manager immediately."""
    global VEHICLE_MODEL_PATH
    global PLATE_MODEL_PATH
    global DEFAULT_CAMERA_URL
    global INFER_SIZE
    global CONF_THRESHOLD
    global IOU_THRESHOLD
    global MAX_VEHICLE_DET
    global TARGET_FPS
    global TIMER_INTERVAL_MS
    global OCR_CONF_THRESHOLD
    global OCR_MIN_W
    global OCR_MIN_H
    global OCR_PREPROCESS

    data = runtime_settings or settings_manager.settings

    VEHICLE_MODEL_PATH = resolve_model_path(
        data.get("vehicle_model_path", ""),
        "vehicle_yolov8s_best_v2.pt",
    )
    PLATE_MODEL_PATH = resolve_model_path(
        data.get("plate_model_path", ""),
        "customlpr.pt",
    )
    DEFAULT_CAMERA_URL = data.get(
        "camera_url",
        settings_manager.DEFAULT_SETTINGS["camera_url"],
    )

    INFER_SIZE = int(data.get("infer_size", 640))
    CONF_THRESHOLD = float(data.get("conf_threshold", 0.25))
    IOU_THRESHOLD = float(data.get("iou_threshold", 0.45))
    MAX_VEHICLE_DET = int(data.get("max_vehicle_det", 20))

    TARGET_FPS = max(1, min(60, int(data.get("target_fps", 20))))
    TIMER_INTERVAL_MS = int(1000 / TARGET_FPS)

    OCR_CONF_THRESHOLD = float(data.get("ocr_confidence", 0.50))
    OCR_MIN_W = int(data.get("ocr_min_width", 30))
    OCR_MIN_H = int(data.get("ocr_min_height", 12))

    OCR_PREPROCESS = {
        "grayscale": True,
        "contrast": True,
        "sharpen": False,
        "resize_scale": 2.0,
    }


SNAPSHOT_DIR.mkdir(exist_ok=True)
refresh_from_settings()
settings_manager.register_settings_listener(refresh_from_settings)

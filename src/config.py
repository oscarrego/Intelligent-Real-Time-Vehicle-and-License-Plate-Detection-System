"""
Central configuration layer for project paths and dynamic runtime settings.

All user-configurable values are loaded from settings.json via settings_manager.py.
"""

from pathlib import Path
import torch
from src.settings_manager import get_setting


# ---------------------------------------------------------
# BASE PROJECT PATHS
# ---------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[1]
APP_DIR = BASE_DIR / "app"
SRC_DIR = BASE_DIR / "src"
MODELS_DIR = BASE_DIR / "models"
SNAPSHOT_DIR = BASE_DIR / "snapshots"
DETECTIONS_DB = BASE_DIR / "detections.db"


# ---------------------------------------------------------
# RESOLVE MODEL PATHS (accepts relative or absolute)
# ---------------------------------------------------------
def resolve_model_path(path_from_settings: str, fallback: str):
    """
    Handles:
    - Short relative paths: 'vehicle.pt'
    - Relative inside models/: 'weights/vehicle.pt'
    - Absolute paths: 'E:/Project/models/...'
    """
    if not path_from_settings:
        path_from_settings = fallback

    p = Path(path_from_settings)

    # If absolute → use directly
    if p.is_absolute():
        return p

    # Otherwise treat as relative to MODELS_DIR
    return MODELS_DIR / p


# ---------------------------------------------------------
# YOLO MODEL FILES (safe fallback)
# ---------------------------------------------------------
VEHICLE_MODEL_PATH = resolve_model_path(
    get_setting("vehicle_model_path", ""),
    "vehicle_yolov8s_best_v2.pt"
)

PLATE_MODEL_PATH = resolve_model_path(
    get_setting("plate_model_path", ""),
    "license_plate_recognition_v1.pt"
)


# ---------------------------------------------------------
# CAMERA SETTINGS
# ---------------------------------------------------------
DEFAULT_CAMERA_URL = get_setting(
    "camera_url",
    "http://xxx.xxx.xx.xxx:xxxx/video"
)


# ---------------------------------------------------------
# YOLO INFERENCE SETTINGS
# ---------------------------------------------------------
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

INFER_SIZE = get_setting("infer_size", 640)
CONF_THRESHOLD = get_setting("conf_threshold", 0.25)
IOU_THRESHOLD = get_setting("iou_threshold", 0.45)
MAX_VEHICLE_DET = get_setting("max_vehicle_det", 20)


# ---------------------------------------------------------
# FPS CONTROL
# ---------------------------------------------------------
TARGET_FPS = get_setting("target_fps", 20)
TIMER_INTERVAL_MS = int(1000 / TARGET_FPS)


# ---------------------------------------------------------
# OCR SETTINGS (always ON)
# ---------------------------------------------------------
OCR_ENABLED = True   # detect_window controls it; not user-configurable anymore
OCR_CONF_THRESHOLD = get_setting("ocr_confidence", 0.50)

OCR_MIN_W = get_setting("ocr_min_width", 30)
OCR_MIN_H = get_setting("ocr_min_height", 12)

OCR_PREPROCESS = {
    "grayscale": True,
    "contrast": True,
    "sharpen": False,
    "resize_scale": 2.0,
}


# ---------------------------------------------------------
# ENSURE SNAPSHOT FOLDER EXISTS
# ---------------------------------------------------------
SNAPSHOT_DIR.mkdir(exist_ok=True)

"""
Global configuration for YOLO models, camera, FPS settings, and OCR.
"""

from pathlib import Path
import torch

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
# YOLO MODEL FILES
# ---------------------------------------------------------
VEHICLE_MODEL_FILE = "vehicle_yolov8s_best_v2.pt"
PLATE_MODEL_FILE   = "license_plate_recognition_v1.pt"

VEHICLE_MODEL_PATH = MODELS_DIR / VEHICLE_MODEL_FILE
PLATE_MODEL_PATH   = MODELS_DIR / PLATE_MODEL_FILE

# ---------------------------------------------------------
# CAMERA SETTINGS
# ---------------------------------------------------------
DEFAULT_CAMERA_URL = "http://xxx.xxx.xx.xxx:xxxx/video"

# ---------------------------------------------------------
# YOLO INFERENCE SETTINGS (Optimized for Moving Vehicles)
# ---------------------------------------------------------
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Let YOLO internally resize to 640 for accuracy
INFER_SIZE = 640

# Motion-friendly thresholds
CONF_THRESHOLD = 0.20
IOU_THRESHOLD  = 0.30

# Allow more bounding boxes in heavy traffic
MAX_VEHICLE_DET = 20

# ---------------------------------------------------------
# FPS CONTROL
# ---------------------------------------------------------
TARGET_FPS = 20
TIMER_INTERVAL_MS = int(1000 / TARGET_FPS)

# ---------------------------------------------------------
# OCR SETTINGS (EasyOCR)
# ---------------------------------------------------------
OCR_ENABLED = True
OCR_ENGINE = "easyocr"
OCR_LANGS = ['en']

# Minimum OCR confidence
OCR_CONF_THRESHOLD = 0.40

# Minimum crop size for OCR
OCR_MIN_W = 30
OCR_MIN_H = 12

# OCR preprocessing settings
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

# src/config.py
"""
Global configuration for YOLO models, camera, paths, FPS settings, and OCR.
"""

from pathlib import Path
import torch

# ---------------------------------------------------------
# BASE PROJECT PATH
# ---------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[1]    # YOLO_Realtime/
APP_DIR = BASE_DIR / "app"
SRC_DIR = BASE_DIR / "src"
MODELS_DIR = BASE_DIR / "models"
SNAPSHOT_DIR = BASE_DIR / "snapshots"
DETECTIONS_DB = BASE_DIR / "detections.db"

# ---------------------------------------------------------
# YOLO MODEL FILES
# ---------------------------------------------------------
VEHICLE_MODEL_FILE = "vehicle_yolov8s_best_v2.pt"    # your latest vehicle model
PLATE_MODEL_FILE   = "license_plate_recognition_v1.pt"

VEHICLE_MODEL_PATH = MODELS_DIR / VEHICLE_MODEL_FILE
PLATE_MODEL_PATH   = MODELS_DIR / PLATE_MODEL_FILE

# ---------------------------------------------------------
# CAMERA SETTINGS
# ---------------------------------------------------------
DEFAULT_CAMERA_URL = "http://xxx.xxx.xx.xxx:xxxx/video"   # Your DroidCam URL

# ---------------------------------------------------------
# YOLO INFERENCE SETTINGS
# ---------------------------------------------------------
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
INFER_SIZE = 640          # image size for inference
CONF_THRESHOLD = 0.35      # detection confidence for vehicles & plates
IOU_THRESHOLD = 0.5

MAX_VEHICLE_DET = 10       # maximum detections per frame

# ---------------------------------------------------------
# FPS CONTROL
# ---------------------------------------------------------
TARGET_FPS = 12            # Timer-driven frame processing
TIMER_INTERVAL_MS = int(1000 / TARGET_FPS)

# ---------------------------------------------------------
# SNAPSHOTS
# ---------------------------------------------------------
SNAPSHOT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------
# OCR / EASYOCR SETTINGS
# ---------------------------------------------------------
# OCR languages (Indian number plates = alphanumeric, so 'en' is enough)
OCR_LANGS = ['en']

# Only accept OCR text if confidence >= this threshold
OCR_CONF_THRESHOLD = 0.45

# Preprocessing settings for OCR
OCR_PREPROCESS = {
    "sharpen": True,         # increase clarity
    "contrast": True,        # CLAHE enhancement
    "resize_scale": 2.0,     # enlarge crop ×2 before OCR
    "grayscale": True,       # convert to grayscale first
    "adaptive_threshold": False  # optional, turned off for now
}

# Skip OCR if crop is too small
OCR_MIN_W = 30
OCR_MIN_H = 12

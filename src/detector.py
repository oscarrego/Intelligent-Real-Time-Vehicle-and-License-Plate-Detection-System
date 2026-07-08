from ultralytics import YOLO
import torch
import numpy as np
import cv2
import easyocr
from pathlib import Path
import re

# All configuration values now come from settings.json → config.py
from src.config import (
    VEHICLE_MODEL_PATH,
    PLATE_MODEL_PATH,
    INFER_SIZE,
    CONF_THRESHOLD,
    IOU_THRESHOLD,
    MAX_VEHICLE_DET,
    OCR_CONF_THRESHOLD,
    OCR_ENABLED,
    OCR_MIN_W,
    OCR_MIN_H,
)


class YOLOWrapper:
    """
    Lightweight YOLO wrapper:
    - vehicle detection
    - plate detection
    - EasyOCR wrapper
    - format cleaning + validation
    - async warm-up (not in __init__)
    """

    def __init__(self, vehicle_model_path: Path = None, plate_model_path: Path = None, device: str = None):

        # ----------------------------------------------------
        # DEVICE SELECTOR
        # ----------------------------------------------------
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"

        self.device = device

        # ----------------------------------------------------
        # MODEL PATHS FROM settings.json (via config.py)
        # ----------------------------------------------------
        vehicle_model_path = vehicle_model_path or VEHICLE_MODEL_PATH
        plate_model_path   = plate_model_path or PLATE_MODEL_PATH

        # ----------------------------------------------------
        # LOAD MODELS (FAST)
        # ----------------------------------------------------
        self.vehicle_model = YOLO(str(vehicle_model_path))
        self.plate_model   = YOLO(str(plate_model_path))

        # Config-driven inference settings
        self.infer_size = INFER_SIZE
        self.conf       = CONF_THRESHOLD
        self.iou        = IOU_THRESHOLD
        self.max_det    = MAX_VEHICLE_DET
        self.ocr_conf   = OCR_CONF_THRESHOLD

        # OCR runtime
        self.ocr_enabled = OCR_ENABLED
        self.ocr_reader  = None

        print("[YOLO] Models loaded (no warm-up yet).")

    # ==================================================================
    # ASYNC WARM-UP ROUTINE (called externally)
    # ==================================================================
    def warm_up(self):
        """Run dummy predictions on background thread."""
        print("[YOLO] Warm-up started...")

        dummy = np.zeros((480, 640, 3), dtype=np.uint8)

        try:
            self.vehicle_model.predict(dummy, imgsz=self.infer_size, verbose=False)
            self.plate_model.predict(dummy, imgsz=self.infer_size, verbose=False)
            print("[YOLO] Warm-up complete.")
        except Exception as e:
            print("[YOLO] Warm-up error:", e)

    # ==================================================================
    # OCR CONTROL
    # ==================================================================
    def set_ocr_enabled(self, enabled: bool):
        self.ocr_enabled = enabled
        if not enabled:
            self.ocr_reader = None
        print(f"[YOLO] OCR Enabled = {enabled}")

    # ==================================================================
    # VEHICLE DETECTION
    # ==================================================================
    def detect_vehicles(self, frame: np.ndarray):
        """Return list of dicts: {xyxy, cls, conf}."""

        results = self.vehicle_model.predict(
            frame,
            imgsz=self.infer_size,
            conf=self.conf,
            iou=self.iou,
            max_det=self.max_det,
            device=self.device,
            verbose=False
        )

        output = []
        if len(results) and len(results[0].boxes):

            boxes   = results[0].boxes
            xyxy    = boxes.xyxy.cpu().numpy()
            cls_arr = boxes.cls.cpu().numpy()
            confs   = boxes.conf.cpu().numpy()

            for i in range(len(xyxy)):
                x1, y1, x2, y2 = map(int, xyxy[i])
                output.append({
                    "xyxy": (x1, y1, x2, y2),
                    "cls": int(cls_arr[i]),
                    "conf": float(confs[i])
                })

        return output

    # ==================================================================
    # LICENSE PLATE DETECTION
    # ==================================================================
    def detect_plates_in_crop(self, crop: np.ndarray):
        """Return list of dicts: {xyxy, conf} for plates inside vehicle crop."""

        if crop is None or crop.size == 0:
            return []

        h, w = crop.shape[:2]
        if h < 20 or w < 20:
            return []

        results = self.plate_model.predict(
            crop,
            imgsz=self.infer_size,
            conf=self.conf,
            iou=self.iou,
            max_det=5,
            device=self.device,
            verbose=False
        )

        out = []
        if len(results) and len(results[0].boxes):

            boxes = results[0].boxes
            xyxy  = boxes.xyxy.cpu().numpy()
            confs = boxes.conf.cpu().numpy()

            for i in range(len(xyxy)):
                x1, y1, x2, y2 = map(int, xyxy[i])
                out.append({
                    "xyxy": (x1, y1, x2, y2),
                    "conf": float(confs[i])
                })

        return out

    # ==================================================================
    # TEXT CLEANUP + FORMAT VALIDATION
    # ==================================================================
    def clean_text(self, text: str):
        if not text:
            return None
        text = text.strip().replace(" ", "").replace("-", "")
        text = ''.join(ch for ch in text if ch.isalnum())
        return text.upper()

    def is_valid_plate(self, text: str):
        """Basic India-style validation."""
        if not text:
            return False

        t = self.clean_text(text)
        pattern = r'^[A-Z]{2}\d{1,2}[A-Z]{1,2}\d{1,4}$'

        return re.match(pattern, t) is not None

    # ==================================================================
    # EASY OCR PIPELINE
    # ==================================================================
    def read_plate_text(self, crop: np.ndarray):
        if not self.ocr_enabled:
            return None

        if crop is None or crop.size == 0:
            return None

        h, w = crop.shape[:2]
        if w < OCR_MIN_W or h < OCR_MIN_H:
            return None

        # Lazy-load OCR on first use
        if self.ocr_reader is None:
            print("[EasyOCR] Loading...")
            self.ocr_reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())
            print("[EasyOCR] Ready")

        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

        try:
            results = self.ocr_reader.readtext(gray)
        except Exception:
            return None

        if not results:
            return None

        # Choose highest-confidence text result
        best_text = None
        best_conf = -1

        for (_, text, conf) in results:
            if conf > best_conf:
                best_conf = conf
                best_text = text

        if best_conf < self.ocr_conf:
            return None

        return self.clean_text(best_text)

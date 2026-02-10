# src/detector.py

from ultralytics import YOLO
import torch
import numpy as np
import cv2
import easyocr
from pathlib import Path
import re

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
     - EasyOCR reading (RAW grayscale only — no sharpening/thresholding)
     - minimal cleaning (strip/uppercase)
     - plate-format validator (non-destructive)
    """

    def __init__(self, vehicle_model_path: Path = None, plate_model_path: Path = None, device: str = None):

        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = device

        vehicle_model_path = vehicle_model_path or VEHICLE_MODEL_PATH
        plate_model_path   = plate_model_path or PLATE_MODEL_PATH

        # load models
        self.vehicle_model = YOLO(str(vehicle_model_path))
        self.plate_model   = YOLO(str(plate_model_path))

        # settings
        self.infer_size = INFER_SIZE
        self.conf       = CONF_THRESHOLD
        self.iou        = IOU_THRESHOLD
        self.max_det    = MAX_VEHICLE_DET
        self.ocr_conf   = OCR_CONF_THRESHOLD

        # OCR
        self.ocr_enabled = OCR_ENABLED
        self.ocr_reader  = None

        # warm-up for stable FPS
        dummy = np.zeros((480, 640, 3), dtype=np.uint8)
        try:
            self.vehicle_model.predict(dummy, imgsz=self.infer_size, verbose=False)
            self.plate_model.predict(dummy, imgsz=self.infer_size, verbose=False)
        except Exception:
            # ignore warm-up failures (device differences)
            pass

    # ---------------------------------------------------------
    def set_ocr_enabled(self, enabled: bool):
        """Enable/disable OCR and unload reader when disabled."""
        self.ocr_enabled = enabled
        if not enabled:
            self.ocr_reader = None
        print(f"[YOLO] OCR Enabled = {enabled}")

    # ========================================================
    # VEHICLE DETECTION
    # ========================================================
    def detect_vehicles(self, frame: np.ndarray):
        """Return list of {xyxy, cls, conf} — uses YOLO predict with imgsz param."""
        results = self.vehicle_model.predict(
            frame,
            imgsz=self.infer_size,
            conf=self.conf,
            iou=self.iou,
            max_det=self.max_det,
            device=self.device,
            verbose=False
        )

        out = []
        if len(results) and len(results[0].boxes):
            boxes   = results[0].boxes
            xyxy    = boxes.xyxy.cpu().numpy()
            cls_arr = boxes.cls.cpu().numpy()
            confs   = boxes.conf.cpu().numpy()

            for i in range(len(xyxy)):
                x1, y1, x2, y2 = map(int, xyxy[i])
                out.append({
                    "xyxy": (x1, y1, x2, y2),
                    "cls": int(cls_arr[i]),
                    "conf": float(confs[i])
                })

        return out

    # ========================================================
    # PLATE DETECTION
    # ========================================================
    def detect_plates_in_crop(self, crop: np.ndarray):
        """Detect plate boxes inside a cropped vehicle image (returns local xyxy and conf)."""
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

    # ========================================================
    # CLEAN / VALIDATE OCR TEXT (NON-DESTRUCTIVE)
    # ========================================================
    def clean_text(self, text: str):
        """
        Minimal cleaning: strip, remove spaces/dashes, keep only alnum, uppercase.
        Does NOT attempt to guess or replace characters.
        """
        if not text:
            return None
        text = text.strip().replace(" ", "").replace("-", "")
        text = ''.join(ch for ch in text if ch.isalnum())
        return text.upper()

    def is_valid_plate(self, text: str):
        """
        Permissive validator for common Indian plate patterns.
        Returns True if cleaned text matches pattern like:
           AA NN AA N{1,4}  (e.g. KA19MR1084)
        This function is only a validator — it does not alter text.
        """
        if not text:
            return False
        t = self.clean_text(text)
        # Pattern: 2 letters, 1-2 digits, 1-2 letters, 1-4 digits
        pattern = r'^[A-Z]{2}\d{1,2}[A-Z]{1,2}\d{1,4}$'
        return re.match(pattern, t) is not None

    # ========================================================
    # EASYOCR — RAW (NO PREPROCESSING)
    # ========================================================
    def read_plate_text(self, crop: np.ndarray):
        """
        Read plate text using EasyOCR with RAW grayscale input (no sharpen/threshold).
        Returns cleaned string if confidence >= threshold, otherwise None.
        """
        if not self.ocr_enabled:
            return None

        if crop is None or crop.size == 0:
            return None

        h, w = crop.shape[:2]
        if w < OCR_MIN_W or h < OCR_MIN_H:
            return None

        # lazy load EasyOCR
        if self.ocr_reader is None:
            print("[EasyOCR] Loading...")
            self.ocr_reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())
            print("[EasyOCR] Ready")

        # raw grayscale only
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

        try:
            results = self.ocr_reader.readtext(gray)
        except Exception:
            return None

        if not results:
            return None

        # pick best confidence candidate
        best_text = None
        best_conf = -1.0
        for (_, text, conf) in results:
            if conf > best_conf:
                best_text = text
                best_conf = conf

        if best_text is None or best_conf < self.ocr_conf:
            return None

        return self.clean_text(best_text)

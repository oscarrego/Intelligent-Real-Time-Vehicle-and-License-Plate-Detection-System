from ultralytics import YOLO
import torch
import numpy as np
from pathlib import Path
import cv2
from paddleocr import PaddleOCR
import re

from src.config import (
    VEHICLE_MODEL_PATH,
    PLATE_MODEL_PATH,
    INFER_SIZE,
    CONF_THRESHOLD,
    IOU_THRESHOLD,
    MAX_VEHICLE_DET,
    OCR_CONF_THRESHOLD
)

# ---------------------------------------------------------
# CHARACTER CORRECTION RULES (Indian License Plate Patterns)
# ---------------------------------------------------------
REPLACEMENTS = {
    "0": ["O", "D", "Q"],
    "1": ["I", "L", "|"],
    "2": ["Z"],
    "5": ["S"],
    "6": ["G"],
    "8": ["B"],
    "9": ["g", "q"],
}

VALID_STATE_CODES = [
    "KA","MH","DL","TN","KL","GJ","UP","RJ","PB","HR","BR","WB","MP","CG","AP","TS","OD",
    "UK","HP","JK","GA","AS","TR","MN","NL","AR","SK","PY","LD","CH"
]

class YOLOWrapper:
    """
    YOLO + Plate Detection + PaddleOCR + Smart Plate Correction
    """

    def __init__(self, vehicle_model_path: Path = None, plate_model_path: Path = None, device: str = None):

        if device is None:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.device = device

        vehicle_model_path = vehicle_model_path or VEHICLE_MODEL_PATH
        plate_model_path = plate_model_path or PLATE_MODEL_PATH

        self.vehicle_model = YOLO(str(vehicle_model_path))
        self.plate_model   = YOLO(str(plate_model_path))

        self.infer_size = INFER_SIZE
        self.conf = CONF_THRESHOLD
        self.iou = IOU_THRESHOLD
        self.max_det = MAX_VEHICLE_DET
        self.ocr_conf = OCR_CONF_THRESHOLD

        # ------------------------------------------
        # LAZY LOAD OCR (IMPORTANT FIX)
        # ------------------------------------------
        # Do NOT load PaddleOCR here (it freezes GUI!)
        self.ocr_reader = None

    # -------------------------------------------------------------
    # VEHICLE DETECTION
    # -------------------------------------------------------------
    def detect_vehicles(self, frame: np.ndarray):
        h0, w0 = frame.shape[:2]
        imgsz = self.infer_size

        infer_frame = cv2.resize(frame, (imgsz, imgsz))

        results = self.vehicle_model.predict(
            infer_frame, conf=self.conf, iou=self.iou,
            max_det=self.max_det, device=self.device, verbose=False
        )

        out = []
        if len(results) and len(results[0].boxes):
            boxes = results[0].boxes
            xyxy = boxes.xyxy.cpu().numpy()
            cls_arr = boxes.cls.cpu().numpy().astype(int)
            confs = boxes.conf.cpu().numpy()

            scale_x = w0 / imgsz
            scale_y = h0 / imgsz

            for i in range(len(xyxy)):
                x1, y1, x2, y2 = xyxy[i]
                out.append({
                    "xyxy": (int(x1 * scale_x), int(y1 * scale_y), int(x2 * scale_x), int(y2 * scale_y)),
                    "cls": int(cls_arr[i]),
                    "conf": float(confs[i])
                })
        return out

    # -------------------------------------------------------------
    # PLATE DETECTION IN CROP
    # -------------------------------------------------------------
    def detect_plates_in_crop(self, crop: np.ndarray):
        if crop is None or crop.size == 0:
            return []
        h, w = crop.shape[:2]
        if h < 25 or w < 25:
            return []

        imgsz = self.infer_size

        try:
            infer_crop = cv2.resize(crop, (imgsz, imgsz))
        except:
            return []

        results = self.plate_model.predict(
            infer_crop, conf=self.conf, iou=self.iou,
            max_det=5, device=self.device, verbose=False
        )

        out = []
        if len(results) and len(results[0].boxes):
            boxes = results[0].boxes
            xyxy = boxes.xyxy.cpu().numpy()
            confs = boxes.conf.cpu().numpy()

            scale_x = w / imgsz
            scale_y = h / imgsz

            for i in range(len(xyxy)):
                x1, y1, x2, y2 = xyxy[i]
                out.append({
                    "xyxy": (int(x1 * scale_x), int(y1 * scale_y), int(x2 * scale_x), int(y2 * scale_y)),
                    "conf": float(confs[i])
                })
        return out

    # -------------------------------------------------------------
    # CLEANUP & CORRECTION
    # -------------------------------------------------------------
    def correct_plate_text(self, raw: str):
        if not raw:
            return None

        raw = raw.upper().replace(" ", "").replace("-", "")
        raw = ''.join(ch for ch in raw if ch.isalnum())

        if len(raw) < 4:
            return raw

        corrected = ""
        for ch in raw:
            fixed = ch
            for correct_digit, wrong_list in REPLACEMENTS.items():
                if ch in wrong_list:
                    fixed = correct_digit
            corrected += fixed

        # State code (light repair)
        match = re.match(r"([A-Z]{1,2})(.*)", corrected)
        if match:
            st = match.group(1)
            if st not in VALID_STATE_CODES and len(st) == 1:
                if corrected.startswith("K"):
                    corrected = "KA" + corrected[1:]
                elif corrected.startswith("M"):
                    corrected = "MH" + corrected[1:]

        return corrected

    # -------------------------------------------------------------
    # FINAL OCR USING LAZY-LOADED PADDLEOCR
    # -------------------------------------------------------------
    def read_plate_text(self, crop: np.ndarray):
        if crop is None or crop.size == 0:
            return None

        # ---------- LAZY LOAD OCR HERE (REAL FIX) ----------
        if self.ocr_reader is None:
            print("Loading PaddleOCR... (This happens only once)")
            self.ocr_reader = PaddleOCR(lang='en')
            print("PaddleOCR Ready!")

        rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)

        try:
            result = self.ocr_reader.ocr(rgb)
        except Exception:
            return None

        if not result:
            return None

        best_text = None
        best_conf = -1

        for entry in result:
            try:
                cand = entry[1]

                if isinstance(cand, (list, tuple)) and len(cand) >= 2:
                    txt, conf = cand[0], float(cand[1])
                elif isinstance(cand, str):
                    txt = cand
                    conf = float(entry[2]) if len(entry) > 2 else 0.0
                else:
                    txt = entry[-2]
                    conf = float(entry[-1])

            except:
                continue

            if conf > best_conf:
                best_conf = conf
                best_text = txt

        if best_text is None:
            return None

        if best_conf < self.ocr_conf:
            return None

        return self.correct_plate_text(best_text)

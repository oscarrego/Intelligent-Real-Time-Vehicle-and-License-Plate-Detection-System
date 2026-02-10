# src/detector.py

from ultralytics import YOLO
import torch
import numpy as np
from pathlib import Path
import cv2
import easyocr

from src.config import (
    VEHICLE_MODEL_PATH,
    PLATE_MODEL_PATH,
    INFER_SIZE,
    CONF_THRESHOLD,
    IOU_THRESHOLD,
    MAX_VEHICLE_DET,
    OCR_CONF_THRESHOLD
)


class YOLOWrapper:
    """
    Wrapper around YOLOv8 models for:
    - Vehicle detection
    - License plate detection
    - OCR preprocessing + text extraction
    """

    def __init__(self, vehicle_model_path: Path = None, plate_model_path: Path = None, device: str = None):

        if device is None:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.device = device

        vehicle_model_path = vehicle_model_path or VEHICLE_MODEL_PATH
        plate_model_path   = plate_model_path   or PLATE_MODEL_PATH

        self.vehicle_model = YOLO(str(vehicle_model_path))
        self.plate_model   = YOLO(str(plate_model_path))

        self.infer_size = INFER_SIZE
        self.conf = CONF_THRESHOLD
        self.iou = IOU_THRESHOLD
        self.max_det = MAX_VEHICLE_DET
        self.ocr_conf = OCR_CONF_THRESHOLD

        self.ocr_reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())

    # -------------------------------------------------------------
    def detect_vehicles(self, frame: np.ndarray):
        h0, w0 = frame.shape[:2]
        imgsz = self.infer_size

        infer_frame = cv2.resize(frame, (imgsz, imgsz))

        results = self.vehicle_model.predict(
            infer_frame,
            conf=self.conf,
            iou=self.iou,
            max_det=self.max_det,
            device=self.device,
            verbose=False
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
    def detect_plates_in_crop(self, crop: np.ndarray):
        imgsz = self.infer_size
        infer_crop = cv2.resize(crop, (imgsz, imgsz))

        results = self.plate_model.predict(
            infer_crop,
            conf=self.conf,
            iou=self.iou,
            max_det=5,
            device=self.device,
            verbose=False
        )

        out = []

        if len(results) and len(results[0].boxes):
            boxes = results[0].boxes
            xyxy = boxes.xyxy.cpu().numpy()
            confs = boxes.conf.cpu().numpy()

            scale_x = crop.shape[1] / imgsz
            scale_y = crop.shape[0] / imgsz

            for i in range(len(xyxy)):
                x1, y1, x2, y2 = xyxy[i]
                out.append({
                    "xyxy": (int(x1 * scale_x), int(y1 * scale_y), int(x2 * scale_x), int(y2 * scale_y)),
                    "conf": float(confs[i])
                })

        return out

    # -------------------------------------------------------------
    def preprocess_for_ocr(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        kernel = np.array([[0, -1, 0],
                           [-1, 5, -1],
                           [0, -1, 0]])
        sharp = cv2.filter2D(gray, -1, kernel)

        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(sharp)

        enlarged = cv2.resize(enhanced, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
        return enlarged

    # -------------------------------------------------------------
    def read_plate_text(self, crop: np.ndarray):
        pre = self.preprocess_for_ocr(crop)

        results = self.ocr_reader.readtext(pre, detail=1, paragraph=False)

        if not results:
            return None

        best = max(results, key=lambda x: x[2])
        text = best[1]
        conf = best[2]

        if conf < self.ocr_conf:
            return None

        text = (
            text.upper()
                .replace(" ", "")
                .replace("-", "")
        )

        text = ''.join(ch for ch in text if ch.isalnum())

        if len(text) == 0:
            return None

        return text

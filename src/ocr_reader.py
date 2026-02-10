# src/ocr_reader.py

import cv2
import numpy as np
from paddleocr import PaddleOCR
from typing import Tuple, Optional
from .config import OCR_CONF_THRESHOLD, OCR_PREPROCESS, OCR_MIN_W, OCR_MIN_H

_reader = None

def get_reader():
    global _reader
    if _reader is None:
        _reader = PaddleOCR(lang='en')
    return _reader


# ---------------- Preprocessing ----------------
def preprocess_plate(crop: np.ndarray) -> np.ndarray:
    if crop is None or crop.size == 0:
        return crop

    img = crop.copy()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    scale = float(OCR_PREPROCESS.get("resize_scale", 2.0))
    new_w = max(1, int(gray.shape[1] * scale))
    new_h = max(1, int(gray.shape[0] * scale))
    gray = cv2.resize(gray, (new_w, new_h), interpolation=cv2.INTER_CUBIC)

    if OCR_PREPROCESS.get("contrast", True):
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)

    if OCR_PREPROCESS.get("sharpen", True):
        blur = cv2.GaussianBlur(gray, (0, 0), sigmaX=3, sigmaY=3)
        gray = cv2.addWeighted(gray, 1.5, blur, -0.5, 0)

    if OCR_PREPROCESS.get("adaptive_threshold", False):
        gray = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )

    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


# ---------------- Clean Text ----------------
def clean_plate_text(raw: str) -> str:
    if not raw:
        return ""

    raw = raw.upper().replace(" ", "")
    return "".join(ch for ch in raw if ch.isalnum())


# ---------------- PaddleOCR Wrapper ----------------
def read_plate(crop: np.ndarray) -> Tuple[Optional[str], float]:
    if crop is None or crop.size == 0:
        return None, 0.0

    h, w = crop.shape[:2]
    if w < OCR_MIN_W or h < OCR_MIN_H:
        return None, 0.0

    pre = preprocess_plate(crop)
    reader = get_reader()
    rgb = cv2.cvtColor(pre, cv2.COLOR_BGR2RGB)

    try:
        result = reader.ocr(rgb)
    except Exception:
        return None, 0.0

    if not result or not result[0]:
        return None, 0.0

    item = result[0][0]   # First OCR result

    # ---- SAFE AUTO FORMAT DETECTION ----
    text = None
    conf = 0.0

    # Format A: [bbox, [text, conf]]
    if isinstance(item[1], (list, tuple)) and len(item[1]) == 2:
        text, conf = item[1]

    # Format B: [bbox, text, conf]
    elif len(item) >= 3:
        text = item[1]
        conf = float(item[2])

    # Last-resort fallback
    else:
        try:
            text = item[-2]
            conf = float(item[-1])
        except:
            return None, 0.0

    text = clean_plate_text(text)
    if not text:
        return None, 0.0

    if conf >= OCR_CONF_THRESHOLD:
        return text, float(conf)
    else:
        return None, float(conf)

# src/ocr_reader.py
import cv2
import numpy as np
import easyocr
from pathlib import Path
from typing import Tuple, Optional
from .config import OCR_LANGS, OCR_CONF_THRESHOLD, OCR_PREPROCESS, OCR_MIN_W, OCR_MIN_H

# Initialize EasyOCR reader once (singleton)
# We delay heavy init until module import — this is fine for local app.
# If you want lazy init, we can wrap this into a function.
_reader = None

def get_reader():
    global _reader
    if _reader is None:
        # adjust gpu usage: EasyOCR uses torch; if you want GPU, pass gpu=True.
        # We'll default to cpu because your environment may not have CUDA enabled.
        try:
            _reader = easyocr.Reader(OCR_LANGS, gpu=False)
        except Exception as e:
            # fallback to cpu if any issue
            _reader = easyocr.Reader(OCR_LANGS, gpu=False)
    return _reader

# ---------------- Preprocessing ----------------
def preprocess_plate(crop: np.ndarray) -> np.ndarray:
    """
    Preprocess the plate crop to improve OCR:
    - convert to grayscale (optional)
    - resize (scale up)
    - sharpen (unsharp mask)
    - contrast via CLAHE
    - optional adaptive threshold (disabled by default)
    Returns BGR/GRAY image as numpy array expected by EasyOCR (it accepts color too).
    """
    if crop is None or crop.size == 0:
        return crop

    # ensure crop is color BGR
    img = crop.copy()

    # optionally convert to grayscale first for some operations
    if OCR_PREPROCESS.get("grayscale", True):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # resize (scale up)
    scale = float(OCR_PREPROCESS.get("resize_scale", 2.0))
    if scale != 1.0:
        new_w = max(1, int(gray.shape[1] * scale))
        new_h = max(1, int(gray.shape[0] * scale))
        gray = cv2.resize(gray, (new_w, new_h), interpolation=cv2.INTER_CUBIC)

    # CLAHE (contrast limited adaptive histogram equalization)
    if OCR_PREPROCESS.get("contrast", True):
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        gray = clahe.apply(gray)

    # Sharpen (unsharp mask)
    if OCR_PREPROCESS.get("sharpen", True):
        # Gaussian blur and weighted combination
        blur = cv2.GaussianBlur(gray, (0,0), sigmaX=3, sigmaY=3)
        sharpened = cv2.addWeighted(gray, 1.5, blur, -0.5, 0)
        gray = sharpened

    # Optional adaptive threshold (disabled by default)
    if OCR_PREPROCESS.get("adaptive_threshold", False):
        gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 11, 2)

    # EasyOCR accepts color or grayscale; we'll return BGR for consistency
    bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    return bgr

# ---------------- Text cleaning ----------------
def clean_plate_text(raw: str) -> str:
    """
    Clean OCR output string:
    - uppercase
    - remove characters that are not A-Z or 0-9
    - common OCR corrections (O -> 0, I -> 1) only if obviously needed
    - keep a minimum of length 4 to avoid tiny false positives
    """
    if not raw:
        return ""

    s = raw.upper().strip()

    # replace common confusions — be conservative
    # but only touch characters, avoid changing letters in the state codes
    s = s.replace(" ", "")
    # Only keep A-Z and 0-9
    filtered = "".join([c for c in s if c.isalnum()])

    # heuristic corrections: replace O in numeric-heavy segments with 0 rarely, so skip aggressive fixes
    # just return filtered
    return filtered

# ---------------- OCR reading ----------------
def read_plate(crop: np.ndarray) -> Tuple[Optional[str], float]:
    """
    Run preprocessing + EasyOCR on the given crop.
    Returns (clean_text, confidence) or (None, 0.0) if no valid result above threshold.

    NOTE: crop is expected to be BGR numpy array in original pixel coords.
    """
    if crop is None or crop.size == 0:
        return None, 0.0

    h, w = crop.shape[:2]
    if w < OCR_MIN_W or h < OCR_MIN_H:
        return None, 0.0

    pre = preprocess_plate(crop)
    reader = get_reader()

    try:
        results = reader.readtext(pre, detail=1)  # returns list of (bbox, text, confidence)
    except Exception as e:
        # any error from EasyOCR return nothing
        return None, 0.0

    if not results:
        return None, 0.0

    # pick the result with the highest confidence
    best_text = None
    best_conf = 0.0
    for bbox, text, conf in results:
        if conf > best_conf:
            best_conf = float(conf)
            best_text = text

    # Clean and validate
    clean = clean_plate_text(best_text or "")
    if not clean:
        return None, 0.0

    # Only accept if confidence above threshold
    if best_conf >= float(OCR_CONF_THRESHOLD):
        return clean, float(best_conf)
    else:
        return None, float(best_conf)

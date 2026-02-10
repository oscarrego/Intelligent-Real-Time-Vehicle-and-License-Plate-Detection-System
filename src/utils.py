# src/utils.py
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np
from .config import SNAPSHOT_DIR

SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

def draw_vehicle_box(img, xyxy, label="obj", color=(0,255,0), thickness=2):
    x1,y1,x2,y2 = xyxy
    # corner style (like you had)
    w_box = max(1, x2 - x1)
    h_box = max(1, y2 - y1)
    corner_len = max(12, int(min(w_box, h_box) * 0.22))
    # top-left
    cv2.line(img, (x1, y1), (x1 + corner_len, y1), color, thickness)
    cv2.line(img, (x1, y1), (x1, y1 + corner_len), color, thickness)
    # top-right
    cv2.line(img, (x2, y1), (x2 - corner_len, y1), color, thickness)
    cv2.line(img, (x2, y1), (x2, y1 + corner_len), color, thickness)
    # bottom-left
    cv2.line(img, (x1, y2), (x1 + corner_len, y2), color, thickness)
    cv2.line(img, (x1, y2), (x1, y2 - corner_len), color, thickness)
    # bottom-right
    cv2.line(img, (x2, y2), (x2 - corner_len, y2), color, thickness)
    cv2.line(img, (x2, y2), (x2, y2 - corner_len), color, thickness)

    # label background (white) with black text
    (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
    pad_x = 8
    pad_y = 6
    box_x1 = x1
    box_y2 = y1 - 6
    box_y1 = box_y2 - (text_h + pad_y)
    box_x2 = x1 + text_w + pad_x
    if box_y1 < 0:
        box_y1 = y1
        box_y2 = y1 + text_h + pad_y
    cv2.rectangle(img, (box_x1, box_y1), (box_x2, box_y2), (255,255,255), -1)
    cv2.putText(img, label, (box_x1 + 6, box_y2 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,0), 2)

def draw_plate_box(img, xyxy, color=(0,255,255), thickness=2):
    """Draw ONLY the rectangle — no text."""
    x1, y1, x2, y2 = xyxy
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)


def save_snapshot(frame, prefix="snapshot"):
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = SNAPSHOT_DIR / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(str(file_path), frame)
    return file_path

def bgr_to_qimage(frame):
    """Convert BGR numpy array to QImage for display in PyQt."""
    from PyQt5.QtGui import QImage
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bytes_per_line = ch * w
    return QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()

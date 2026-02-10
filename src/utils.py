# src/utils.py
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np
from .config import SNAPSHOT_DIR

SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# CLEAN YOLO-STYLE VEHICLE BOX + LABEL (WHITE BOX + BLUE TEXT)
# ---------------------------------------------------------
def draw_vehicle_box(img, xyxy, label="car", color=(255, 255, 255), thickness=2):
    x1, y1, x2, y2 = xyxy

    # Draw clean rectangle (white border)
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

    # Text size
    (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 1)

    # Background behind label
    cv2.rectangle(
        img,
        (x1, y1 - text_h - 10),
        (x1 + text_w + 10, y1),
        (255, 255, 255),  # white box
        -1
    )

    # Blue text (exact style like your sample)
    cv2.putText(
        img,
        label,
        (x1 + 5, y1 - 5),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),  # BLUE text
        2
    )


# ---------------------------------------------------------
# SIMPLE RECTANGLE FOR PLATE BOX
# ---------------------------------------------------------
def draw_plate_box(img, xyxy, color=(0, 255, 255), thickness=2):
    x1, y1, x2, y2 = xyxy
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)


# ---------------------------------------------------------
# SAVE SNAPSHOT
# ---------------------------------------------------------
def save_snapshot(frame, prefix="snapshot"):
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = SNAPSHOT_DIR / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(str(file_path), frame)
    return file_path


# ---------------------------------------------------------
# CONVERT BGR FRAME TO QIMAGE FOR PYQT UI
# ---------------------------------------------------------
def bgr_to_qimage(frame):
    from PyQt5.QtGui import QImage
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bytes_per_line = ch * w
    return QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()

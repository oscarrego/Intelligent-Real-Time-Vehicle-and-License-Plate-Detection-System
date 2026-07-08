# src/utils.py (PyQt6 SAFE + FAST VERSION)

import cv2
import numpy as np
from datetime import datetime
from pathlib import Path

from PyQt6.QtGui import QImage
from src.config import SNAPSHOT_DIR

# Ensure snapshot folder exists
SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------
# CLEAN YOLO-STYLE VEHICLE BOX
# ---------------------------------------------------------
def draw_vehicle_box(img, xyxy, label="vehicle", color=(255, 255, 255), thickness=2):
    x1, y1, x2, y2 = xyxy

    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)

    cv2.rectangle(
        img,
        (x1, y1 - th - 10),
        (x1 + tw + 10, y1),
        (255, 255, 255),
        -1
    )

    cv2.putText(
        img,
        label,
        (x1 + 5, y1 - 5),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),
        2,
        cv2.LINE_AA
    )

# ---------------------------------------------------------
# SIMPLE PLATE BOX
# ---------------------------------------------------------
def draw_plate_box(img, xyxy, color=(0, 255, 255), thickness=2):
    x1, y1, x2, y2 = xyxy
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

# ---------------------------------------------------------
# SAVE SNAPSHOT
# ---------------------------------------------------------
def save_snapshot(frame, prefix="snapshot"):
    file_path = SNAPSHOT_DIR / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(str(file_path), frame)
    return file_path

# ---------------------------------------------------------
# Convert BGR → QImage (PyQt6)
# ---------------------------------------------------------
def bgr_to_qimage(frame):
    """
    HIGH-PERFORMANCE PyQt6 conversion.
    NO .copy() — prevents TypeError and boosts FPS.
    """
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    h, w, ch = rgb.shape
    bytes_per_line = ch * w

    return QImage(
        rgb.data,
        w,
        h,
        bytes_per_line,
        QImage.Format.Format_RGB888
    )

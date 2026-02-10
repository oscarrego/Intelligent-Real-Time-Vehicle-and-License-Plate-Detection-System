# src/utils.py

import cv2
import numpy as np
from datetime import datetime
from pathlib import Path

from src.config import SNAPSHOT_DIR

# Ensure snapshot folder exists
SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# CLEAN YOLO-STYLE VEHICLE BOX + LABEL (WHITE BG + BLUE TEXT)
# ---------------------------------------------------------
def draw_vehicle_box(img, xyxy, label="vehicle", color=(255, 255, 255), thickness=2):
    """
    Draws a clean bounding box + label exactly like a YOLO UI box.
    White rectangle with blue text on top.
    """
    x1, y1, x2, y2 = xyxy

    # Main bounding box (white)
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

    # Compute label text size
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)

    # Label background box
    cv2.rectangle(
        img,
        (x1, y1 - th - 10),
        (x1 + tw + 10, y1),
        (255, 255, 255),  # white background
        -1                # filled
    )

    # Text (blue)
    cv2.putText(
        img,
        label,
        (x1 + 5, y1 - 5),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),   # blue
        2,
        cv2.LINE_AA
    )


# ---------------------------------------------------------
# SIMPLE PLATE BOX (YELLOW)
# ---------------------------------------------------------
def draw_plate_box(img, xyxy, color=(0, 255, 255), thickness=2):
    """
    Draws a simple yellow rectangle around the detected number plate.
    """
    x1, y1, x2, y2 = xyxy
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)


# ---------------------------------------------------------
# SAVE SNAPSHOT WITH TIMESTAMP
# ---------------------------------------------------------
def save_snapshot(frame, prefix="snapshot"):
    """
    Saves a snapshot image inside snapshots/ folder.
    """
    file_path = SNAPSHOT_DIR / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(str(file_path), frame)
    return file_path


# ---------------------------------------------------------
# CONVERT BGR IMAGE TO QIMAGE FOR PYQT DISPLAY
# ---------------------------------------------------------
def bgr_to_qimage(frame):
    """
    Convert OpenCV BGR frame → QImage for PyQt video preview.
    """
    from PyQt5.QtGui import QImage

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bytes_per_line = ch * w

    return QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()

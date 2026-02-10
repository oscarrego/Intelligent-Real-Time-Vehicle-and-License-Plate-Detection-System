# app/detect_window.py

import time
import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QMessageBox
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt, QThread, pyqtSignal

from src.detector import YOLOWrapper
from src.utils import draw_vehicle_box, draw_plate_box, save_snapshot, bgr_to_qimage
from src.config import DEFAULT_CAMERA_URL, TARGET_FPS

from app.database import DatabaseHelper   # DB helper


# ============================================================
# DETECTION WORKER – runs in background thread
# ============================================================

class DetectionWorker(QThread):

    frame_ready = pyqtSignal(object)  # Annotated BGR frame
    status      = pyqtSignal(str)
    fps         = pyqtSignal(float)
    count       = pyqtSignal(int)
    ocr_text    = pyqtSignal(str)

    def __init__(self, camera_url=DEFAULT_CAMERA_URL, parent=None):
        super().__init__(parent)

        self.camera_url = camera_url
        self.detector = YOLOWrapper()

        self.cap = None
        self.db = None                      # DB created inside thread
        self.last_saved_plate = None        # Avoid duplicate DB save
        self._running = False

        self.target_interval = 1.0 / TARGET_FPS

    # --------------------------------------------------------
    def run(self):

        # Create DB inside thread (fixes SQLite thread crash)
        if self.db is None:
            self.db = DatabaseHelper()

        # Open camera stream
        self.cap = cv2.VideoCapture(self.camera_url)
        if not self.cap.isOpened():
            self.status.emit("error:camera")
            return

        self._running = True

        while self._running:

            start_t = time.time()

            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.03)
                continue

            original = frame.copy()
            annotated = original.copy()

            # ============================
            # VEHICLE DETECTION
            # ============================
            vehicles = self.detector.detect_vehicles(frame)
            plates_all = []

            # ============================
            # PLATE + OCR
            # ============================
            for v in vehicles:
                x1, y1, x2, y2 = v["xyxy"]
                vehicle_crop = original[y1:y2, x1:x2]

                plate_list = self.detector.detect_plates_in_crop(vehicle_crop)

                for p in plate_list:
                    px1, py1, px2, py2 = p["xyxy"]

                    fx1 = x1 + px1
                    fy1 = y1 + py1
                    fx2 = x1 + px2
                    fy2 = y1 + py2

                    plate_crop = original[fy1:fy2, fx1:fx2]

                    text = None
                    if plate_crop.size > 0:
                        text = self.detector.read_plate_text(plate_crop)

                        if text:
                            self.ocr_text.emit(text)

                            # Save to DB only when plate changes
                            if text != self.last_saved_plate:
                                self.last_saved_plate = text

                                self.db.save_plate_history(
                                    plate_text=text,
                                    confidence=1.0,
                                    vehicle_class=v["cls"],
                                    frame=original,
                                    plate_crop=plate_crop
                                )

                    plates_all.append({
                        "xyxy": (fx1, fy1, fx2, fy2),
                        "text": text
                    })

            # ============================
            # DRAW VEHICLES
            # ============================
            for v in vehicles:
                x1, y1, x2, y2 = v["xyxy"]
                cls_name = self.detector.vehicle_model.names[v["cls"]]
                draw_vehicle_box(annotated, (x1, y1, x2, y2), cls_name)

            # ============================
            # DRAW PLATES + TEXT
            # ============================
            for p in plates_all:
                (x1, y1, x2, y2) = p["xyxy"]

                # Only rectangle
                draw_plate_box(annotated, (x1, y1, x2, y2))

                # OCR text (uppercase)
                if p["text"]:
                    cv2.putText(
                        annotated,
                        p["text"],
                        (x1, y1 - 8),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 255),
                        2,
                        cv2.LINE_AA
                    )

            # ============================
            # FPS + OUTPUT
            # ============================
            elapsed = time.time() - start_t
            fps_val = 1.0 / elapsed if elapsed > 0 else 0.0

            self.fps.emit(fps_val)
            self.count.emit(len(vehicles))
            self.frame_ready.emit(annotated)

            # Control FPS
            delay = self.target_interval - elapsed
            if delay > 0:
                time.sleep(delay)

        # Cleanup
        if self.cap and self.cap.isOpened():
            self.cap.release()

        self.status.emit("stopped")

    # --------------------------------------------------------
    def stop(self):
        self._running = False
        self.wait(2000)


# ============================================================
# UI WINDOW (LIVE DETECTOR)
# ============================================================

class DetectWindow(QWidget):

    def __init__(self, parent=None, camera_url=DEFAULT_CAMERA_URL):
        super().__init__(parent)

        self.setWindowTitle("Vehicle Detection - Local")
        self.setGeometry(200, 100, 900, 700)

        self.camera_url = camera_url
        self.worker = DetectionWorker(camera_url=self.camera_url)

        self.latest_frame = None

        self.init_ui()
        self.connect_signals()

    # --------------------------------------------------------
    def init_ui(self):
        layout = QVBoxLayout(self)

        # TITLE
        self.title = QLabel("🚗 YOLOv8 Vehicle + Plate Detection")
        self.title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        layout.addWidget(self.title)

        # VIDEO FEED
        self.image_label = QLabel("Camera feed will appear here")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        layout.addWidget(self.image_label, stretch=1)

        # CONTROLS
        controls = QHBoxLayout()
        self.start_btn = QPushButton("▶ Start")
        self.stop_btn  = QPushButton("⏹ Stop")
        self.snap_btn  = QPushButton("💾 Snapshot")
        self.status_label = QLabel("Status: Idle")

        controls.addWidget(self.start_btn)
        controls.addWidget(self.stop_btn)
        controls.addWidget(self.snap_btn)
        controls.addWidget(self.status_label)

        layout.addLayout(controls)

        # FOOTER (FPS + Count)
        footer = QHBoxLayout()
        self.fps_label = QLabel("FPS: 0.0")
        self.count_label = QLabel("Vehicles: 0")

        footer.addWidget(self.fps_label)
        footer.addStretch()
        footer.addWidget(self.count_label)

        layout.addLayout(footer)

        # Button actions
        self.start_btn.clicked.connect(self.start_detection)
        self.stop_btn.clicked.connect(self.stop_detection)
        self.snap_btn.clicked.connect(self.save_snapshot)

    # --------------------------------------------------------
    def connect_signals(self):
        self.worker.frame_ready.connect(self.on_frame)
        self.worker.status.connect(self.on_status)
        self.worker.fps.connect(lambda v: self.fps_label.setText(f"FPS: {v:.1f}"))
        self.worker.count.connect(lambda c: self.count_label.setText(f"Vehicles: {c}"))
        self.worker.ocr_text.connect(self.on_ocr_text)

    # --------------------------------------------------------
    def start_detection(self):
        if not self.worker.isRunning():
            self.worker.start()
            self.status_label.setText("Status: Running")

    # --------------------------------------------------------
    def stop_detection(self):
        if self.worker.isRunning():
            self.worker.stop()
            self.status_label.setText("Status: Stopping...")

    # --------------------------------------------------------
    def on_status(self, msg):
        if msg == "error:camera":
            QMessageBox.critical(self, "Camera Error", "Cannot open camera.")
        self.status_label.setText(f"Status: {msg}")

    # --------------------------------------------------------
    def on_frame(self, frame):
        self.latest_frame = frame
        pix = QPixmap.fromImage(bgr_to_qimage(frame))

        self.image_label.setPixmap(
            pix.scaled(self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    # --------------------------------------------------------
    def on_ocr_text(self, text):
        self.status_label.setText(f"OCR: {text}")

    # --------------------------------------------------------
    def save_snapshot(self):
        if self.latest_frame is None:
            QMessageBox.warning(self, "Error", "No frame available.")
            return

        path = save_snapshot(self.latest_frame)
        self.status_label.setText(f"Saved: {path.name}")

    # --------------------------------------------------------
    def closeEvent(self, event):
        try:
            if self.worker.isRunning():
                self.worker.stop()
        except:
            pass
        event.accept()

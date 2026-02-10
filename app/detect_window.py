import time
import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QMessageBox
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer

from src.detector import YOLOWrapper
from src.utils import draw_vehicle_box, draw_plate_box, save_snapshot, bgr_to_qimage
from src.config import DEFAULT_CAMERA_URL, TARGET_FPS, OCR_ENABLED

from app.database import DatabaseHelper
from src.icon_loader import load_icon

DEBUG_MODE = False


# ===================================================================
# SEGMENT-LOCKED OCR STABILIZATION THREAD
# ===================================================================

class DetectionWorker(QThread):

    frame_ready = pyqtSignal(object)
    status      = pyqtSignal(str)
    fps         = pyqtSignal(float)
    count       = pyqtSignal(int)
    ocr_text    = pyqtSignal(str)

    def split_segments(self, text):
        if len(text) < 6:
            return None
        return text[0:2], text[2:4], text[4:6], text[6:]

    def valid_segment(self, seg, type_):
        return seg.isalpha() if type_ == "letters" else seg.isdigit()

    def __init__(self, camera_url=DEFAULT_CAMERA_URL, parent=None):
        super().__init__(parent)

        self.camera_url = camera_url
        self.detector = YOLOWrapper()

        self.cap = None
        self.db = None
        self._running = False
        self.ocr_enabled = OCR_ENABLED
        self.target_interval = 1.0 / TARGET_FPS

        # Stabilized OCR segment storage
        self.seg_lock = {
            "s1": {"value": None, "last": None, "count": 0},
            "s2": {"value": None, "last": None, "count": 0},
            "s3": {"value": None, "last": None, "count": 0},
            "s4": {"value": None, "last": None, "count": 0},
        }

        self.seg_required = 3

    def reset_ocr(self):
        for k in self.seg_lock:
            self.seg_lock[k] = {"value": None, "last": None, "count": 0}

    def set_ocr_state(self, state: bool):
        self.ocr_enabled = state
        self.detector.set_ocr_enabled(state)

    def run(self):

        if self.db is None:
            self.db = DatabaseHelper()

        self.cap = cv2.VideoCapture(self.camera_url)
        if not self.cap.isOpened():
            self.status.emit("error:camera")
            return

        self._running = True

        while self._running:
            start = time.time()
            ret, frame = self.cap.read()
            if not ret:
                continue

            original = frame.copy()
            annotated = frame.copy()

            vehicles = self.detector.detect_vehicles(original)
            plates = []

            if len(vehicles) == 0:
                self.reset_ocr()

            for v in vehicles:

                x1, y1, x2, y2 = v["xyxy"]
                crop = original[y1:y2, x1:x2]
                if crop.size == 0:
                    continue

                plate_list = self.detector.detect_plates_in_crop(crop)
                if not plate_list:
                    continue

                best_p = max(plate_list, key=lambda p: p["conf"])
                px1, py1, px2, py2 = best_p["xyxy"]

                fx1 = x1 + px1
                fy1 = y1 + py1
                fx2 = x1 + px2
                fy2 = y1 + py2

                plate_crop = original[fy1:fy2, fx1:fx2]
                final_text = None

                if self.ocr_enabled:
                    raw_text = self.detector.read_plate_text(plate_crop)

                    if raw_text:
                        segs = self.split_segments(raw_text)
                        if segs:
                            s1, s2, s3, s4 = segs

                            mapping = [
                                (s1, "letters", "s1"),
                                (s2, "digits",  "s2"),
                                (s3, "letters", "s3"),
                                (s4, "digits",  "s4"),
                            ]

                            for seg, type_, key in mapping:
                                if not self.valid_segment(seg, type_):
                                    continue

                                lock = self.seg_lock[key]

                                if seg == lock["last"]:
                                    lock["count"] += 1
                                else:
                                    lock["last"] = seg
                                    lock["count"] = 1

                                if lock["count"] >= self.seg_required:
                                    lock["value"] = seg

                            locked = [
                                self.seg_lock["s1"]["value"],
                                self.seg_lock["s2"]["value"],
                                self.seg_lock["s3"]["value"],
                                self.seg_lock["s4"]["value"],
                            ]

                            if all(locked):
                                final_text = "".join(locked)
                                try:
                                    self.db.save_plate_history(
                                        -1,
                                        final_text,
                                        best_p["conf"],
                                        v["cls"],
                                        original,
                                        plate_crop
                                    )
                                except:
                                    pass

                plates.append({"xyxy": (fx1, fy1, fx2, fy2), "text": final_text})

            # Draw boxes
            for v in vehicles:
                draw_vehicle_box(
                    annotated,
                    v["xyxy"],
                    f"{self.detector.vehicle_model.names[v['cls']]}",
                )

            for p in plates:
                draw_plate_box(annotated, p["xyxy"])
                if p["text"]:
                    cv2.putText(
                        annotated,
                        p["text"],
                        (p["xyxy"][0], p["xyxy"][1] - 5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.75,
                        (0, 255, 255),
                        2,
                        cv2.LINE_AA
                    )
                    self.ocr_text.emit(p["text"])

            dt = time.time() - start
            fps_val = 1.0 / dt if dt > 0 else 0

            self.fps.emit(fps_val)
            self.count.emit(len(vehicles))
            self.frame_ready.emit(annotated)

            sleep_t = self.target_interval - dt
            if sleep_t > 0:
                time.sleep(sleep_t)

        if self.cap and self.cap.isOpened():
            self.cap.release()

        self.status.emit("stopped")

    def stop(self):
        self._running = False
        self.wait(2000)



# ===================================================================
# UI WINDOW (UPDATED WITH CLOCK, WATERMARK, CENTERING)
# ===================================================================

class DetectWindow(QWidget):

    ICON_SIZE = QSize(22, 22)

    def __init__(self, parent=None, camera_url=DEFAULT_CAMERA_URL):
        super().__init__(parent)

        self.setWindowTitle("AutoVision Pro — Live Monitor")
        self.setGeometry(200, 100, 900, 700)

        self.worker = DetectionWorker(camera_url)
        self.latest_frame = None
        self.ocr_enabled = OCR_ENABLED

        self.init_ui()
        self.center_window()
        self.connect_signals()
        self.update_icons()
        self.update_ocr_button()

        # Clock timer
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()

    # --------------------------------------------------------
    def center_window(self):
        """Center DetectWindow on screen."""
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    # --------------------------------------------------------
    def init_ui(self):

        layout = QVBoxLayout(self)

        title = QLabel("AutoVision Pro — Vehicle & ANPR System © 2025 Oscar")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        layout.addWidget(title)

        self.image_label = QLabel("Camera feed loading…")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        layout.addWidget(self.image_label, stretch=1)

        btn_row = QHBoxLayout()

        self.start_btn = QPushButton("Start")
        self.stop_btn  = QPushButton("Stop")
        self.snap_btn  = QPushButton("Snapshot")

        self.ocr_btn = QPushButton()
        self.ocr_btn.setFixedWidth(120)
        self.ocr_btn.clicked.connect(self.toggle_ocr)

        self.status_label = QLabel("Status: Idle")

        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.stop_btn)
        btn_row.addWidget(self.snap_btn)
        btn_row.addWidget(self.ocr_btn)
        btn_row.addWidget(self.status_label)

        layout.addLayout(btn_row)

        footer = QHBoxLayout()

        self.fps_label = QLabel("FPS: 0.0")
        self.count_label = QLabel("Vehicles: 0")
        self.clock_label = QLabel("Time: --:--:--")

        footer.addWidget(self.fps_label)
        footer.addStretch()
        footer.addWidget(self.count_label)
        footer.addStretch()
        footer.addWidget(self.clock_label)

        layout.addLayout(footer)

        self.start_btn.clicked.connect(self.start_detection)
        self.stop_btn.clicked.connect(self.stop_detection)
        self.snap_btn.clicked.connect(self.save_snapshot)

    # --------------------------------------------------------
    def update_clock(self):
        from datetime import datetime
        self.clock_label.setText("Time: " + datetime.now().strftime("%H:%M:%S"))

    # --------------------------------------------------------
    def update_icons(self):
        self.start_btn.setIcon(load_icon("play-circle", self.ICON_SIZE))
        self.stop_btn.setIcon(load_icon("stop-circle", self.ICON_SIZE))
        self.snap_btn.setIcon(load_icon("camera", self.ICON_SIZE))

    # --------------------------------------------------------
    def update_ocr_button(self):
        if self.ocr_enabled:
            self.ocr_btn.setText("OCR: ON")
            self.ocr_btn.setStyleSheet("background-color: #28a745; color: white;")
        else:
            self.ocr_btn.setText("OCR: OFF")
            self.ocr_btn.setStyleSheet("background-color: #6c757d; color: white;")

    # --------------------------------------------------------
    def toggle_ocr(self):
        self.ocr_enabled = not self.ocr_enabled
        self.update_ocr_button()
        self.worker.set_ocr_state(self.ocr_enabled)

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
        """
        LIVE PREVIEW ONLY — Add watermark BEFORE converting to QImage.
        """

        # ----------------------------------------------------------
        # WATERMARK (LIVE ONLY — NOT SAVED)
        # ----------------------------------------------------------
        wm_text = "AutoVision Pro @Oscar"
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.6
        thickness = 2

        (text_w, text_h), _ = cv2.getTextSize(wm_text, font, scale, thickness)
        x = frame.shape[1] - text_w - 15
        y = frame.shape[0] - 15

        # Shadow
        cv2.putText(frame, wm_text, (x+2, y+2), font, scale, (0, 0, 0), thickness+1, cv2.LINE_AA)
        # Main text
        cv2.putText(frame, wm_text, (x, y), font, scale, (255, 255, 255), thickness, cv2.LINE_AA)

        self.latest_frame = frame

        # ----------------------------------------------------------
        # DISPLAY
        # ----------------------------------------------------------
        pix = QPixmap.fromImage(bgr_to_qimage(frame))
        self.image_label.setPixmap(
            pix.scaled(
                self.image_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )

    # --------------------------------------------------------
    def on_ocr_text(self, text):
        self.status_label.setText(f"OCR: {text}")

    # --------------------------------------------------------
    def save_snapshot(self):
        if self.latest_frame is None:
            QMessageBox.warning(self, "Error", "No frame available.")
            return

        fp = save_snapshot(self.latest_frame)
        self.status_label.setText(f"Saved: {fp.name}")

    # --------------------------------------------------------
    def closeEvent(self, event):
        try:
            if self.worker.isRunning():
                self.worker.stop()
        except:
            pass
        event.accept()

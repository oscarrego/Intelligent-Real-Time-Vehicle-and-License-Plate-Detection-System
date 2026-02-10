# app/detect_window.py

import time
import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QMessageBox
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize

from src.detector import YOLOWrapper
from src.utils import draw_vehicle_box, draw_plate_box, save_snapshot, bgr_to_qimage
from src.config import DEFAULT_CAMERA_URL, TARGET_FPS

from src.tracker import SimpleTracker
from app.database import DatabaseHelper
from src.icon_loader import load_icon       # THEME-AWARE ICON LOADER


DEBUG_MODE = False


# ============================================================
# BACKGROUND DETECTION THREAD
# ============================================================

class DetectionWorker(QThread):

    frame_ready = pyqtSignal(object)
    status      = pyqtSignal(str)
    fps         = pyqtSignal(float)
    count       = pyqtSignal(int)
    ocr_text    = pyqtSignal(str)

    def __init__(self, camera_url=DEFAULT_CAMERA_URL, parent=None):
        super().__init__(parent)

        self.camera_url = camera_url
        self.detector = YOLOWrapper()
        self.tracker = SimpleTracker(iou_threshold=0.3, max_age=12)

        self.cap = None
        self.db = None
        self._running = False
        self.target_interval = 1.0 / TARGET_FPS

        # --- Anti-freeze / throttling state ---
        self.last_saved_time = {}     # track_id -> timestamp of last DB save
        self.last_plate_text = {}     # track_id -> last saved plate text
        self.cooldown = 3.0           # seconds: minimum interval between saves for same track
        self.max_ocr_per_frame = 2    # maximum OCR calls per loop (tune as needed)

    # --------------------------------------------------------
    def run(self):

        if self.db is None:
            self.db = DatabaseHelper()

        # Open camera
        self.cap = cv2.VideoCapture(self.camera_url)
        if not self.cap.isOpened():
            self.status.emit("error:camera")
            return

        self._running = True

        while self._running:
            start = time.time()

            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.03)
                continue

            original = frame.copy()
            annotated = frame.copy()
            h0, w0 = frame.shape[:2]

            # VEHICLES
            vehicles = self.detector.detect_vehicles(original)
            boxes = [v["xyxy"] for v in vehicles]

            # TRACKING
            tracks = self.tracker.update(boxes)
            track_infos = []

            for tr in tracks:
                tb = tr["bbox"]
                best_iou = 0
                best_i = -1

                for i, v in enumerate(vehicles):
                    vx1, vy1, vx2, vy2 = v["xyxy"]
                    x1, y1, x2, y2 = tb

                    ix1 = max(x1, vx1)
                    iy1 = max(y1, vy1)
                    ix2 = min(x2, vx2)
                    iy2 = min(y2, vy2)

                    iw = max(0, ix2 - ix1)
                    ih = max(0, iy2 - iy1)
                    inter = iw * ih

                    if inter > 0:
                        areaA = (x2 - x1) * (y2 - y1)
                        areaB = (vx2 - vx1) * (vy2 - vy1)
                        union = areaA + areaB - inter
                        iou = inter / union if union > 0 else 0

                        if iou > best_iou:
                            best_iou = iou
                            best_i = i

                if best_i != -1:
                    t_cls = vehicles[best_i]["cls"]
                    t_conf = vehicles[best_i]["conf"]
                else:
                    t_cls = 0
                    t_conf = 0.0

                track_infos.append({
                    "track_id": tr["id"],
                    "bbox": tr["bbox"],
                    "cls": t_cls,
                    "conf": t_conf,
                    "ocr_done": tr["ocr_done"],
                    "ocr_text": tr["ocr_text"]
                })

            # PLATE DETECTION
            plates = []
            ocr_calls = 0  # limit OCR per frame

            for t in track_infos:
                x1, y1, x2, y2 = t["bbox"]

                vx1 = max(0, x1)
                vy1 = max(0, y1)
                vx2 = min(w0, x2)
                vy2 = min(h0, y2)

                # skip invalid boxes
                if vx2 - vx1 <= 0 or vy2 - vy1 <= 0:
                    continue

                crop = original[vy1:vy2, vx1:vx2]

                # Small cropping check (skip very small tracks)
                ch, cw = crop.shape[:2]
                if cw < 40 or ch < 20:
                    continue

                # Detect plates within crop
                plate_list = self.detector.detect_plates_in_crop(crop)

                if not plate_list:
                    continue

                best_p = max(plate_list, key=lambda p: p.get("conf", 0))
                px1, py1, px2, py2 = best_p["xyxy"]

                fx1 = vx1 + px1
                fy1 = vy1 + py1
                fx2 = vx1 + px2
                fy2 = vy1 + py2

                fx1 = max(0, min(fx1, w0))
                fy1 = max(0, min(fy1, h0))
                fx2 = max(0, min(fx2, w0))
                fy2 = max(0, min(fy2, h0))

                if fx2 - fx1 < 10 or fy2 - fy1 < 10:
                    continue

                plate_crop = original[fy1:fy2, fx1:fx2]
                text = None
                track_id = t["track_id"]

                # If OCR already done for this track, reuse text
                if not t["ocr_done"]:
                    # Throttle OCR calls per frame
                    if ocr_calls >= self.max_ocr_per_frame:
                        # postpone OCR this frame to keep system responsive
                        text = None
                    else:
                        # Per-track cooldown guard
                        now = time.time()
                        last_t = self.last_saved_time.get(track_id, 0)
                        last_txt = self.last_plate_text.get(track_id)

                        # If we have recent save and text known, skip OCR
                        if now - last_t < self.cooldown and last_txt:
                            # skip heavy OCR, re-use last text in overlay
                            text = last_txt
                            # do not write to DB again
                        else:
                            # Perform OCR (may be slow) inside try/except to avoid crashing thread
                            try:
                                ocr_calls += 1
                                text = self.detector.read_plate_text(plate_crop)
                            except Exception:
                                text = None

                            # If we obtained text, decide whether to save (cooldown + changed text)
                            if text:
                                should_save = False
                                now = time.time()
                                if track_id not in self.last_plate_text:
                                    should_save = True
                                elif text != self.last_plate_text.get(track_id):
                                    should_save = True
                                elif now - self.last_saved_time.get(track_id, 0) >= self.cooldown:
                                    should_save = True

                                if should_save:
                                    # Save to DB — wrap in try/except so one failure doesn't stop the loop
                                    try:
                                        self.db.save_plate_history(
                                            track_id,
                                            text,
                                            float(best_p.get("conf", 1)),
                                            int(t["cls"]),
                                            original,
                                            plate_crop
                                        )
                                        # record last saved info
                                        self.last_saved_time[track_id] = now
                                        self.last_plate_text[track_id] = text
                                    except Exception:
                                        # log only if debug
                                        if DEBUG_MODE:
                                            print("DB save failed for track", track_id)
                                # mark tracker ocr done to avoid re-ocr in subsequent frames
                                try:
                                    self.tracker.mark_ocr_done(track_id, text)
                                except Exception:
                                    pass
                else:
                    # already marked done in tracker
                    text = t["ocr_text"] or self.last_plate_text.get(track_id)

                plates.append({
                    "xyxy": (fx1, fy1, fx2, fy2),
                    "text": text,
                    "track_id": track_id
                })

            # DRAW VEHICLES
            for t in track_infos:
                draw_vehicle_box(
                    annotated,
                    t["bbox"],
                    f"{self.detector.vehicle_model.names[t['cls']]} #{t['track_id']}"
                )

            # DRAW PLATES
            for p in plates:
                draw_plate_box(annotated, p["xyxy"])
                if p["text"]:
                    cv2.putText(
                        annotated,
                        f"{p['text']} #{p['track_id']}",
                        (p["xyxy"][0], p["xyxy"][1] - 5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.75,
                        (0, 255, 255),
                        2,
                        cv2.LINE_AA
                    )

            # FPS
            dt = time.time() - start
            fps_val = 1 / dt if dt > 0 else 0

            self.fps.emit(fps_val)
            self.count.emit(len(track_infos))
            self.frame_ready.emit(annotated)

            # FPS control
            sleep_t = self.target_interval - dt
            if sleep_t > 0:
                time.sleep(sleep_t)

        if self.cap and self.cap.isOpened():
            self.cap.release()

        self.status.emit("stopped")

    # --------------------------------------------------------
    def stop(self):
        self._running = False
        self.wait(2000)


# ============================================================
# DETECTION WINDOW UI
# ============================================================

class DetectWindow(QWidget):

    ICON_SIZE = QSize(22, 22)

    def __init__(self, parent=None, camera_url=DEFAULT_CAMERA_URL):
        super().__init__(parent)

        self.setWindowTitle("Vehicle Detection - Live")
        self.setGeometry(200, 100, 900, 700)

        self.worker = DetectionWorker(camera_url=camera_url)
        self.latest_frame = None

        self.init_ui()
        self.connect_signals()

        # Load icons for current theme
        self.update_icons()

    # --------------------------------------------------------
    def init_ui(self):
        layout = QVBoxLayout(self)

        self.title = QLabel("YOLOv8 Vehicle + Plate Detection (Tracking Enabled)")
        self.title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        layout.addWidget(self.title)

        # Video output
        self.image_label = QLabel("Camera feed loading…")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        layout.addWidget(self.image_label, stretch=1)

        # Buttons
        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.stop_btn = QPushButton("Stop")
        self.snap_btn = QPushButton("Snapshot")

        self.status_label = QLabel("Status: Idle")

        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.stop_btn)
        btn_row.addWidget(self.snap_btn)
        btn_row.addWidget(self.status_label)
        layout.addLayout(btn_row)

        # Footer
        footer = QHBoxLayout()
        self.fps_label = QLabel("FPS: 0.0")
        self.count_label = QLabel("Vehicles: 0")
        footer.addWidget(self.fps_label)
        footer.addStretch()
        footer.addWidget(self.count_label)
        layout.addLayout(footer)

        # Connections
        self.start_btn.clicked.connect(self.start_detection)
        self.stop_btn.clicked.connect(self.stop_detection)
        self.snap_btn.clicked.connect(self.save_snapshot)

    # --------------------------------------------------------
    def update_icons(self):
        """Theme-aware icon refresh"""
        self.start_btn.setIcon(load_icon("play-circle", self.ICON_SIZE))
        self.stop_btn.setIcon(load_icon("stop-circle", self.ICON_SIZE))
        self.snap_btn.setIcon(load_icon("camera", self.ICON_SIZE))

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

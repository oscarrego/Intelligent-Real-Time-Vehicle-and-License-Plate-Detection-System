# app/detect_window.py (PyQt6-ready)

import time
import cv2
import numpy as np
import traceback

from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QMessageBox
)
from PyQt6.QtGui import QPixmap, QFont
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QSize, QTimer
)

from src.utils import draw_vehicle_box, draw_plate_box, save_snapshot, bgr_to_qimage
from src.icon_loader import load_icon
from src.settings_manager import settings


DEBUG_MODE = False


# ===================================================================
# DETECTION WORKER
# ===================================================================
class DetectionWorker(QThread):
    frame_ready = pyqtSignal(object)   # will emit numpy array (annotated frame)
    status      = pyqtSignal(str)
    fps         = pyqtSignal(float)
    count       = pyqtSignal(int)
    ocr_text    = pyqtSignal(str)

    def __init__(self, detector, database, parent=None):
        super().__init__(parent)

        self.camera_url      = settings.get("camera_url", 0)
        self.target_interval = 1.0 / float(settings.get("target_fps", 20))

        # Allow detector to be None (defensive)
        from src.settings_manager import get_setting
        self.ocr_enabled = get_setting("ocr_enabled", False)

        self.detector = detector
        if self.detector is not None:
            try:
                # detector API may accept None; guard anyway
                if hasattr(self.detector, "set_ocr_enabled"):
                    self.detector.set_ocr_enabled(self.ocr_enabled)
            except Exception:
                # don't crash worker creation if detector misbehaves
                traceback.print_exc()

        self.db = database

        self.cap = None
        self._running = False

        # Auto reconnect
        self.fail_count = 0
        self.fail_limit = 10
        self.reconnect_delay = 1.0

        # OCR stabilization (kept for compatibility, but strict locking not required now)
        self.seg_lock = {
            "s1": {"value": None, "last": None, "count": 0},
            "s2": {"value": None, "last": None, "count": 0},
            "s3": {"value": None, "last": None, "count": 0},
            "s4": {"value": None, "last": None, "count": 0},
        }
        self.seg_required = 3

        # recent saves to prevent spammy duplication: {(text, vclass): timestamp}
        self._recent_saves = {}
        self._dedup_interval = 5.0  # seconds

    # ---------------- OCR UTILS ----------------
    def split_segments(self, text):
        if not text or len(text) < 6:
            return None
        return text[0:2], text[2:4], text[4:6], text[6:]

    def valid_segment(self, seg, type_):
        if seg is None:
            return False
        return seg.isalpha() if type_ == "letters" else seg.isdigit()

    def reset_ocr(self):
        for k in self.seg_lock:
            self.seg_lock[k] = {"value": None, "last": None, "count": 0}

    def set_ocr_state(self, state: bool):
        self.ocr_enabled = bool(state)
        try:
            if self.detector is not None and hasattr(self.detector, "set_ocr_enabled"):
                self.detector.set_ocr_enabled(self.ocr_enabled)
        except Exception:
            traceback.print_exc()

    # ===================================================================
    # CLEAN STOP
    # ===================================================================
    def stop(self):
        self._running = False
        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass
        # wait briefly for thread to exit
        self.wait(2000)

    # ===================================================================
    # HELPER: decide whether to save this detection (smart rule)
    # ===================================================================
    def _should_save_plate(self, plate_text: str, conf: float, vehicle_class: int) -> bool:
        """
        Decide whether to save a plate into history.
        Rules:
        - plate_text must exist
        - length >= 5
        - alphanumeric only
        - confidence >= 0.30
        - not a recent duplicate (same text + vehicle class within dedup interval)
        """
        if not plate_text:
            return False

        text = plate_text.strip()
        if len(text) < 5:
            return False

        if not text.isalnum():
            return False

        try:
            conf_val = float(conf)
        except Exception:
            conf_val = 0.0

        if conf_val < 0.30:
            return False

        key = (text, int(vehicle_class) if vehicle_class is not None else -1)
        now = time.time()
        last = self._recent_saves.get(key)

        if last and (now - last) < self._dedup_interval:
            # too recent — skip
            return False

        # pass -> record timestamp and allow save
        self._recent_saves[key] = now

        # purge old entries occasionally to keep dict small
        if len(self._recent_saves) > 500:
            cutoff = now - (self._dedup_interval * 3)
            to_del = [k for k, t in self._recent_saves.items() if t < cutoff]
            for k in to_del:
                self._recent_saves.pop(k, None)

        return True

    # ===================================================================
    # THREAD MAIN LOOP
    # ===================================================================
    def run(self):
        # Defensive: ensure detector exists
        if self.detector is None:
            # if detector is missing, inform UI and stop
            self.status.emit("error:detector")
            return

        # Ensure camera_url gets passed as int if it was stored as "0"
        cap_src = self.camera_url
        try:
            # if settings stored "0" as string, convert to int
            if isinstance(cap_src, str) and cap_src.isdigit():
                cap_src = int(cap_src)
        except Exception:
            pass

        self.cap = cv2.VideoCapture(cap_src)
        if not self.cap.isOpened():
            self.status.emit("error:camera")
            return

        self._running = True
        last_reconnect = False

        while self._running:
            start = time.time()
            try:
                ret, frame = self.cap.read()
            except Exception:
                # camera read error -> attempt reconnect
                ret = False

            # ----------------- Reconnect logic -----------------
            if not ret:
                self.fail_count += 1

                if self.fail_count < self.fail_limit:
                    # tiny sleep while waiting for buffer
                    time.sleep(0.001)
                    continue

                self.status.emit("Reconnecting camera…")
                last_reconnect = True

                try:
                    if self.cap and self.cap.isOpened():
                        self.cap.release()
                except:
                    pass

                time.sleep(self.reconnect_delay)
                self.cap = cv2.VideoCapture(cap_src)
                self.fail_count = 0
                continue

            if last_reconnect:
                self.status.emit("Camera connected")
                last_reconnect = False

            self.fail_count = 0

            # copy frames to avoid accidental in-place modifications
            original = frame.copy()
            annotated = frame.copy()

            # detection pipeline (guard with try to avoid worker crash)
            try:
                vehicles = self.detector.detect_vehicles(original) or []
            except Exception:
                vehicles = []
                traceback.print_exc()

            plates = []

            if len(vehicles) == 0:
                self.reset_ocr()

            for v in vehicles:
                try:
                    x1, y1, x2, y2 = v["xyxy"]
                    # clamp coords
                    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
                    crop = original[y1:y2, x1:x2]

                    if crop.size == 0:
                        continue

                    plate_list = []
                    try:
                        plate_list = self.detector.detect_plates_in_crop(crop) or []
                    except Exception:
                        traceback.print_exc()
                        plate_list = []

                    if not plate_list:
                        continue

                    best_p = max(plate_list, key=lambda p: p.get("conf", 0))
                    px1, py1, px2, py2 = best_p["xyxy"]

                    fx1, fy1 = int(x1 + px1), int(y1 + py1)
                    fx2, fy2 = int(x1 + px2), int(y1 + py2)

                    # clamp to image bounds
                    h, w = original.shape[:2]
                    fx1, fy1 = max(0, fx1), max(0, fy1)
                    fx2, fy2 = min(w, fx2), min(h, fy2)

                    plate_crop = original[fy1:fy2, fx1:fx2]

                    display_text = None
                    final_text = None

                    if self.ocr_enabled:
                        try:
                            raw = self.detector.read_plate_text(plate_crop)
                        except Exception:
                            raw = None
                            traceback.print_exc()

                        if raw:
                            # detector.read_plate_text() is expected to return cleaned text (uppercased, alnum)
                            display_text = raw
                            self.ocr_text.emit(raw)

                            # SMART SAVE (EasyOCR): only save meaningful text with reasonable confidence
                            conf_val = best_p.get("conf", 0.0)
                            vcls = v.get("cls", -1)

                            # final_text holds the text that will be recorded (or None)
                            if self._should_save_plate(raw, conf_val, vcls):
                                final_text = raw
                                try:
                                    if self.db is not None:
                                        # Save with same argument order as original implementation:
                                        # (track_id, plate_text, confidence, vehicle_class, frame, plate_crop)
                                        self.db.save_plate_history(
                                            -1,
                                            final_text,
                                            conf_val,
                                            vcls,
                                            original,
                                            plate_crop
                                        )
                                except Exception:
                                    traceback.print_exc()
                        else:
                            # No OCR result for this plate; do not save (we prefer not to save pure blanks)
                            final_text = None

                    # If OCR is disabled, we may still want to allow manual snapshot/save from UI.
                    plates.append({
                        "xyxy": (fx1, fy1, fx2, fy2),
                        "text": final_text,
                        "display": display_text
                    })
                except Exception:
                    traceback.print_exc()
                    continue

            # ---------------- DRAWING ----------------
            try:
                for v in vehicles:
                    try:
                        draw_vehicle_box(annotated, v["xyxy"],
                                         f"{self.detector.vehicle_model.names[v['cls']]}")
                    except Exception:
                        # best-effort: continue drawing others
                        traceback.print_exc()

                for p in plates:
                    draw_plate_box(annotated, p["xyxy"])

                    if p.get("display"):
                        cv2.putText(
                            annotated, p["display"],
                            (p["xyxy"][0], max(20, p["xyxy"][1] - 5)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                            (0, 255, 255), 2
                        )
            except Exception:
                traceback.print_exc()

            # FPS calculation
            dt = time.time() - start
            fps_val = 1.0 / dt if dt > 0 else 0

            # Emit signals
            try:
                self.fps.emit(fps_val)
                self.count.emit(len(vehicles))
                # Emit a copy so buffer reuse doesn't corrupt what's shown
                self.frame_ready.emit(annotated.copy())
            except Exception:
                traceback.print_exc()

            # Sleep to respect target FPS
            sleep_t = self.target_interval - dt
            if sleep_t > 0:
                time.sleep(sleep_t)

        # cleanup
        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass

        self.status.emit("stopped")


# ===================================================================
# DETECT WINDOW UI
# ===================================================================
class DetectWindow(QWidget):

    ICON_SIZE = QSize(22, 22)

    def __init__(self, detector, database, parent=None):
        super().__init__(parent)

        self.detector = detector
        self.database = database
        self.camera_url = settings.get("camera_url", 0)

        self.setWindowTitle("Live Monitor | Blackmagic Vision")
        self.setGeometry(200, 100, 900, 700)

        # APPLY WINDOWS 11 EFFECTS IF AVAILABLE (best-effort)
        try:
            from src.win_effects import apply_win11_effects
            from src.settings_manager import get_setting
            theme = get_setting("theme", "dark").upper()
            apply_win11_effects(int(self.winId()), dark=(theme == "DARK"))
        except Exception:
            # ignore if helper not present or fails
            pass

        # Create worker (worker will check if detector is None at run time)
        self.worker = DetectionWorker(detector, database)
        self.latest_frame = None

        self.init_ui()
        self.center_window()
        self.connect_signals()
        self.update_icons()
        self.update_ocr_button()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()

    def center_window(self):
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.image_label = QLabel("Camera loading…")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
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

    def update_ocr_button(self):
        if getattr(self.worker, "ocr_enabled", False):
            self.ocr_btn.setText("OCR: ON")
            self.ocr_btn.setStyleSheet("background-color:#28a745; color:white;")
        else:
            self.ocr_btn.setText("OCR: OFF")
            self.ocr_btn.setStyleSheet("background-color:#6c757d; color:white;")

    def toggle_ocr(self):
        new_state = not getattr(self.worker, "ocr_enabled", False)
        try:
            self.worker.set_ocr_state(new_state)
        except Exception:
            traceback.print_exc()
        self.update_ocr_button()

    def update_clock(self):
        from datetime import datetime
        self.clock_label.setText("System Clock: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def update_icons(self):
        try:
            self.start_btn.setIcon(load_icon("play-circle", self.ICON_SIZE))
            self.stop_btn.setIcon(load_icon("stop-circle", self.ICON_SIZE))
            self.snap_btn.setIcon(load_icon("camera", self.ICON_SIZE))
        except Exception:
            pass

    def connect_signals(self):
        self.worker.frame_ready.connect(self.on_frame)
        self.worker.status.connect(self.on_status)
        self.worker.fps.connect(lambda v: self.fps_label.setText(f"FPS: {v:.1f}"))
        self.worker.count.connect(lambda c: self.count_label.setText(f"Vehicles: {c}"))
        self.worker.ocr_text.connect(self.on_ocr_text)

    def start_detection(self):
        # Worker checks for detector presence; report to user if missing
        if self.worker.isRunning():
            return

        self.worker.start()
        self.status_label.setText("Status: Running")

    def stop_detection(self):
        if self.worker.isRunning():
            self.worker.stop()
            self.status_label.setText("Status: Stopping...")

    def on_status(self, msg):
        if msg == "error:camera":
            QMessageBox.critical(self, "Camera Error", "Cannot open camera.")
            self.status_label.setText("Status: Camera error")
            return
        if msg == "error:detector":
            QMessageBox.critical(self, "Detector Error", "Detection model not loaded.")
            self.status_label.setText("Status: Detector missing")
            return

        if msg.lower().startswith("reconnecting"):
            self.status_label.setText("Status: Reconnecting camera...")
        elif msg.lower().startswith("camera connected"):
            self.status_label.setText("Status: Running")
        elif msg.lower().startswith("stopped"):
            self.status_label.setText("Status: Stopped")
        else:
            self.status_label.setText(f"Status: {msg}")

    def on_frame(self, frame):
        """
        frame is a numpy array (BGR) emitted by the worker.
        Convert to QImage via src.utils.bgr_to_qimage (PyQt6 QImage) and display.
        """

        try:
            wm_text = "Blackmagic Vision © Desync · Oscar"
            font = cv2.FONT_HERSHEY_SIMPLEX
            scale = 0.6
            thickness = 2

            (tw, th), _ = cv2.getTextSize(wm_text, font, scale, thickness)
            x = frame.shape[1] - tw - 15
            y = frame.shape[0] - 15

            cv2.putText(frame, wm_text, (x+2, y+2), font, scale, (0, 0, 0), thickness+1)
            cv2.putText(frame, wm_text, (x, y), font, scale, (255, 255, 255), thickness)

            self.latest_frame = frame

            # Convert to QImage (expects PyQt6 QImage from src.utils.bgr_to_qimage)
            qimg = bgr_to_qimage(frame)
            pix = QPixmap.fromImage(qimg)

            self.image_label.setPixmap(
                pix.scaled(
                    self.image_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )
        except Exception:
            traceback.print_exc()

    def on_ocr_text(self, text):
        self.status_label.setText(f"OCR: {text}")

    def save_snapshot(self):
        if self.latest_frame is None:
            QMessageBox.warning(self, "Error", "No frame available.")
            return

        try:
            fp = save_snapshot(self.latest_frame)
            self.status_label.setText(f"Saved: {fp.name}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save snapshot:\n{e}")

    def closeEvent(self, event):
        try:
            if self.worker.isRunning():
                self.worker.stop()
        except Exception:
            pass
        event.accept()

import sys
import cv2
import time
import os
import numpy as np
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QImage, QPixmap, QColor, QFont, QMouseEvent
from PyQt5.QtCore import QTimer, QPropertyAnimation, QEasingCurve, Qt, QPoint
from ultralytics import YOLO
import torch


class VehicleDetectionApp(QWidget):
    """
    Frame-by-frame detection version.
    Processes one frame every `target_fps` ticks (controlled by QTimer interval).
    This reduces GPU overload and yields stable, non-freezing UI with high-quality detections.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("YOLOv8 Vehicle + Plate Detection")
        self.setGeometry(200, 100, 950, 750)
        self.setMinimumSize(800, 600)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowSystemMenuHint)

        # Window movement vars
        self.is_dragging = False
        self.drag_position = QPoint()
        self.is_fullscreen = False

        # ==== Models & device ==== (adjust paths if needed)
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        vehicle_model_path = r"E:\Project\Code_and_Files\YOLO_Realtime\models\best.pt"
        plate_model_path   = r"E:\Project\Code_and_Files\YOLO_Realtime\models\lpr.pt"

        # load models once (silent)
        self.vehicle_model = YOLO(vehicle_model_path)
        self.plate_model = YOLO(plate_model_path)

        # Camera source (DroidCam)
        self.camera_url = "http://xxx.xxx.xx.xxx:xxxx/video"
        self.cap = None

        # FPS / timing
        self.last_time = 0.0
        self.fps = 0.0
        self.vehicle_count = 0
        self.annotated_frame = None

        # Frame-by-frame target (stable)
        self.target_fps = 12                  # change if you want faster/slower
        self.timer_interval_ms = int(1000 / self.target_fps)

        # Inference params
        self.infer_size = 640                 # imgsz for inference (balanced accuracy & speed)
        self.conf = 0.35
        self.iou = 0.5
        self.max_det = 10

        # UI Layout (same style)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Header Bar
        header = QHBoxLayout()
        self.title_label = QLabel("🚗 YOLOv8 Vehicle + License Plate Detection")
        self.title_label.setFont(QFont("Segoe UI", 12, QFont.Bold))

        self.min_button = QPushButton("—")
        self.min_button.setFixedWidth(30)
        self.min_button.clicked.connect(self.showMinimized)

        self.full_button = QPushButton("⛶")
        self.full_button.setFixedWidth(30)
        self.full_button.clicked.connect(self.toggle_fullscreen)

        self.close_button = QPushButton("✕")
        self.close_button.setFixedWidth(30)
        self.close_button.clicked.connect(self.close)

        header.addWidget(self.title_label)
        header.addStretch()
        header.addWidget(self.min_button)
        header.addWidget(self.full_button)
        header.addWidget(self.close_button)
        main_layout.addLayout(header)

        # Video feed label
        self.image_label = QLabel("Camera feed will appear here")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #1e1e1e; border-radius: 10px;")
        self.image_label.setScaledContents(True)
        main_layout.addWidget(self.image_label, stretch=1)

        # Controls
        controls = QHBoxLayout()
        self.start_button = QPushButton("▶ Start Detection")
        self.stop_button = QPushButton("⏹ Stop")
        self.save_button = QPushButton("💾 Save Snapshot")
        self.loading_label = QLabel("")
        self.loading_label.setStyleSheet("font-size: 13px; color: #00ffaa;")
        self.loading_label.setAlignment(Qt.AlignCenter)

        self.start_button.clicked.connect(self.start_detection)
        self.stop_button.clicked.connect(self.stop_detection)
        self.save_button.clicked.connect(self.save_snapshot)

        controls.addWidget(self.start_button)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.save_button)
        controls.addWidget(self.loading_label)
        main_layout.addLayout(controls)

        # Footer
        footer = QHBoxLayout()
        self.status_label = QLabel("Status: Idle")
        self.fps_label = QLabel("FPS: 0.0")
        self.count_label = QLabel("Vehicles: 0")
        for lbl in (self.status_label, self.fps_label, self.count_label):
            lbl.setStyleSheet("color: #b0b0b0; font-size: 13px;")
        footer.addWidget(self.status_label)
        footer.addStretch()
        footer.addWidget(self.fps_label)
        footer.addSpacing(15)
        footer.addWidget(self.count_label)
        main_layout.addLayout(footer)

        # Shadow effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.setGraphicsEffect(shadow)

        # Timer — controls frame-by-frame processing
        self.timer = QTimer()
        self.timer.timeout.connect(self.process_and_render_frame)

        # Animation
        self.start_anim = QPropertyAnimation(self.start_button, b"geometry")
        self.start_anim.setDuration(500)
        self.start_anim.setEasingCurve(QEasingCurve.OutBounce)

        # Theme
        self.apply_dark_theme()

    # ----------------------- Start / Stop -----------------------
    def start_detection(self):
        self.cap = cv2.VideoCapture(self.camera_url)
        if not self.cap.isOpened():
            self.status_label.setText("❌ Could not open camera.")
            return

        self.loading_label.setText("Initializing camera...")
        QApplication.processEvents()
        time.sleep(0.5)
        self.loading_label.setText("")

        # Start timer that triggers one full-frame inference per tick
        self.timer.start(self.timer_interval_ms)
        self.status_label.setText("✅ Detection Running")

    def stop_detection(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
        self.status_label.setText("⏸ Detection Stopped")

    # ----------------------- Snapshot -----------------------
    def save_snapshot(self):
        if self.annotated_frame is not None:
            if not os.path.exists("snapshots"):
                os.makedirs("snapshots")
            path = f"snapshots/snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(path, self.annotated_frame)
            self.status_label.setText(f"💾 Saved: {os.path.basename(path)}")

    # ----------------------- Main processing -----------------------
    def process_and_render_frame(self):
        # Capture one frame (frame-by-frame)
        if not self.cap or not self.cap.isOpened():
            return
        ret, frame = self.cap.read()
        if not ret:
            return

        start_t = time.time()

        original = frame.copy()
        annotated = frame.copy()

        # Resize for inference to keep speed (we'll map coords back)
        h0, w0 = frame.shape[:2]
        imgsz = self.infer_size
        infer_frame = cv2.resize(frame, (imgsz, imgsz))

        # Vehicle detection (on chosen device)
        try:
            with torch.no_grad():
                v_results = self.vehicle_model.predict(
                    infer_frame,
                    conf=self.conf,
                    iou=self.iou,
                    max_det=self.max_det,
                    device=self.device,
                    verbose=False
                )
        except Exception as e:
            # if inference fails, skip this frame
            print("Inference error:", e)
            return

        vehicles = []
        if len(v_results) and len(v_results[0].boxes):
            boxes = v_results[0].boxes
            xyxy = boxes.xyxy.cpu().numpy()  # N x 4 relative to infer_frame
            cls_arr = boxes.cls.cpu().numpy().astype(int)
            confs = boxes.conf.cpu().numpy()

            scale_x = w0 / imgsz
            scale_y = h0 / imgsz

            for i in range(xyxy.shape[0]):
                x1, y1, x2, y2 = xyxy[i]
                ox1 = int(x1 * scale_x)
                oy1 = int(y1 * scale_y)
                ox2 = int(x2 * scale_x)
                oy2 = int(y2 * scale_y)
                vehicles.append({
                    "xyxy": (ox1, oy1, ox2, oy2),
                    "cls": int(cls_arr[i]),
                    "conf": float(confs[i])
                })

        # For each vehicle, detect plate inside vehicle crop
        plates = []
        for v in vehicles:
            x1, y1, x2, y2 = v["xyxy"]
            # sanitize box
            x1c, y1c = max(0, x1), max(0, y1)
            x2c, y2c = min(w0 - 1, x2), min(h0 - 1, y2)
            if x2c - x1c < 48 or y2c - y1c < 30:
                continue
            crop = original[y1c:y2c, x1c:x2c]
            if crop.size == 0:
                continue

            crop_infer = cv2.resize(crop, (imgsz, imgsz))
            with torch.no_grad():
                p_results = self.plate_model.predict(
                    crop_infer,
                    conf=self.conf,
                    iou=self.iou,
                    max_det=5,
                    device=self.device,
                    verbose=False
                )

            if len(p_results) and len(p_results[0].boxes):
                p_xyxy = p_results[0].boxes.xyxy.cpu().numpy()
                p_confs = p_results[0].boxes.conf.cpu().numpy()
                scale_xc = (x2c - x1c) / imgsz
                scale_yc = (y2c - y1c) / imgsz
                for j in range(p_xyxy.shape[0]):
                    px1, py1, px2, py2 = p_xyxy[j]
                    fx1 = int(x1c + px1 * scale_xc)
                    fy1 = int(y1c + py1 * scale_yc)
                    fx2 = int(x1c + px2 * scale_xc)
                    fy2 = int(y1c + py2 * scale_yc)
                    plates.append({
                        "xyxy": (fx1, fy1, fx2, fy2),
                        "conf": float(p_confs[j])
                    })

        # Draw vehicles with corner style and white label (exact class name)
        for v in vehicles:
            x1, y1, x2, y2 = v["xyxy"]
            cls = v["cls"]
            label = self.vehicle_model.names[cls] if cls < len(self.vehicle_model.names) else str(cls)

            # corner lines
            w_box = max(1, x2 - x1)
            h_box = max(1, y2 - y1)
            corner_len = max(12, int(min(w_box, h_box) * 0.22))
            thickness = 3
            color = (0, 255, 0)

            # top-left
            cv2.line(annotated, (x1, y1), (x1 + corner_len, y1), color, thickness)
            cv2.line(annotated, (x1, y1), (x1, y1 + corner_len), color, thickness)
            # top-right
            cv2.line(annotated, (x2, y1), (x2 - corner_len, y1), color, thickness)
            cv2.line(annotated, (x2, y1), (x2, y1 + corner_len), color, thickness)
            # bottom-left
            cv2.line(annotated, (x1, y2), (x1 + corner_len, y2), color, thickness)
            cv2.line(annotated, (x1, y2), (x1, y2 - corner_len), color, thickness)
            # bottom-right
            cv2.line(annotated, (x2, y2), (x2 - corner_len, y2), color, thickness)
            cv2.line(annotated, (x2, y2), (x2, y2 - corner_len), color, thickness)

            # white label box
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

            cv2.rectangle(annotated, (box_x1, box_y1), (box_x2, box_y2), (255, 255, 255), -1)
            cv2.putText(annotated, label, (box_x1 + 6, box_y2 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

        # Draw plates and preview overlay on/around plate
        for p in plates:
            fx1, fy1, fx2, fy2 = p["xyxy"]
            cv2.rectangle(annotated, (fx1, fy1), (fx2, fy2), (0, 255, 255), 2)
            cv2.putText(annotated, "Plate", (fx1, max(15, fy1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            try:
                ph = fy2 - fy1
                pw = fx2 - fx1
                if ph > 5 and pw > 5:
                    crop = original[fy1:fy2, fx1:fx2]
                    preview_w = min(220, max(60, pw))
                    preview_h = int(preview_w * (ph / max(1, pw)))
                    oy = fy1 - preview_h - 6
                    if oy < 0:
                        oy = fy2 + 6
                    ox = fx1
                    oy = max(0, min(annotated.shape[0] - preview_h, oy))
                    ox = max(0, min(annotated.shape[1] - preview_w, ox))
                    preview = cv2.resize(crop, (preview_w, preview_h))
                    annotated[oy:oy+preview_h, ox:ox+preview_w] = preview
                    cv2.rectangle(annotated, (ox, oy), (ox+preview_w, oy+preview_h), (50,50,50), 2)
            except Exception:
                pass

        # Overlay FPS & counts
        end_t = time.time()
        proc_time = end_t - start_t
        # compute moving FPS using last processing time
        if self.last_time != 0:
            self.fps = 1.0 / proc_time
        self.last_time = end_t

        h, w, _ = annotated.shape
        cv2.putText(annotated, f"FPS: {self.fps:.1f}", (w - 170, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(annotated, f"Vehicles: {len(vehicles)}", (w - 220, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Convert and display
        rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
        q_img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format_RGB888)
        self.image_label.setPixmap(QPixmap.fromImage(q_img))

        self.fps_label.setText(f"FPS: {self.fps:.1f}")
        self.count_label.setText(f"Vehicles: {len(vehicles)}")
        self.annotated_frame = annotated

    # ----------------------- Theme / UI helpers -----------------------
    def apply_dark_theme(self):
        self.setStyleSheet("""
            QWidget { background-color: #121212; color: #E0E0E0; border-radius: 10px; }
            QPushButton {
                background-color: #333;
                color: white;
                border-radius: 8px;
                padding: 6px;
            }
            QPushButton:hover { background-color: #555; }
            QLabel { color: #E0E0E0; }
        """)

    def toggle_fullscreen(self):
        if not self.is_fullscreen:
            self.showFullScreen()
            self.full_button.setText("❐")
        else:
            self.showNormal()
            self.full_button.setText("⛶")
        self.is_fullscreen = not self.is_fullscreen

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.is_dragging and event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self.is_dragging = False

    def closeEvent(self, event):
        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass
        self.timer.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VehicleDetectionApp()
    window.show()
    sys.exit(app.exec_())

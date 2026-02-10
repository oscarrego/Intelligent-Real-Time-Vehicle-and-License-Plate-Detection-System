import sys
import cv2
import time
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QImage, QPixmap, QColor, QFont, QMouseEvent
from PyQt5.QtCore import QTimer, QPropertyAnimation, QEasingCurve, Qt, QPoint
from ultralytics import YOLO


class VehicleDetectionApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YOLOv8 Vehicle Detection")
        self.setGeometry(200, 100, 950, 750)
        self.setMinimumSize(800, 600)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowSystemMenuHint)

        # --- Window movement vars ---
        self.is_dragging = False
        self.drag_position = QPoint()
        self.is_fullscreen = False

        # --- Load YOLO model ---
        self.model = YOLO(r"E:\Project_30_10_2025(v2)\Code_and_Files\YOLO_Realtime\models\best.pt")

        # --- Camera source ---
        self.camera_url = "http://xxx.xxx.xx.xxx:xxxx/video"
        self.cap = None

        # --- FPS / vehicle vars ---
        self.last_time = 0
        self.fps = 0
        self.vehicle_count = 0
        self.annotated_frame = None

        # --- Main Layout ---
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # -------------------------------------------------
        # Header Bar
        # -------------------------------------------------
        header = QHBoxLayout()
        self.title_label = QLabel("🚗 YOLOv8 Vehicle Detection")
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

        # -------------------------------------------------
        # Video Feed Area
        # -------------------------------------------------
        self.image_label = QLabel("Camera feed will appear here")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #1e1e1e; border-radius: 10px;")
        self.image_label.setScaledContents(True)
        main_layout.addWidget(self.image_label, stretch=1)

        # -------------------------------------------------
        # Control Buttons
        # -------------------------------------------------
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

        # -------------------------------------------------
        # Footer Bar / Status
        # -------------------------------------------------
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

        # -------------------------------------------------
        # Shadow Effect
        # -------------------------------------------------
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.setGraphicsEffect(shadow)

        # -------------------------------------------------
        # Timer for frames
        # -------------------------------------------------
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

        # Animation for start button
        self.start_anim = QPropertyAnimation(self.start_button, b"geometry")
        self.start_anim.setDuration(500)
        self.start_anim.setEasingCurve(QEasingCurve.OutBounce)

        # Apply dark mode by default
        self.apply_dark_theme()

    # -------------------------------------------------
    # Detection logic
    # -------------------------------------------------
    def start_detection(self):
        self.cap = cv2.VideoCapture(self.camera_url)
        if not self.cap.isOpened():
            self.status_label.setText("❌ Could not open camera.")
            return

        self.loading_label.setText("Initializing camera...")
        QApplication.processEvents()
        time.sleep(1)
        self.loading_label.setText("")

        self.timer.start(30)
        self.status_label.setText("✅ Detection Running")

        # Animate button
        geo = self.start_button.geometry()
        self.start_anim.setStartValue(geo)
        self.start_anim.setEndValue(geo.adjusted(-5, -5, 5, 5))
        self.start_anim.start()

    def stop_detection(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
        self.status_label.setText("⏸ Detection Stopped")

    def save_snapshot(self):
        if self.annotated_frame is not None:
            if not os.path.exists("snapshots"):
                os.makedirs("snapshots")
            filename = f"snapshots/snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(filename, self.annotated_frame)
            self.status_label.setText(f"💾 Saved: {os.path.basename(filename)}")

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return

        # FPS calc
        current_time = time.time()
        if self.last_time != 0:
            self.fps = 1.0 / (current_time - self.last_time)
        self.last_time = current_time

        # Run YOLO detection
        results = self.model.predict(frame, conf=0.5, verbose=False)
        annotated_frame = results[0].plot()
        self.vehicle_count = len(results[0].boxes)

        # Overlay FPS & count
        h, w, _ = annotated_frame.shape
        cv2.putText(annotated_frame, f"FPS: {self.fps:.1f}", (w - 160, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(annotated_frame, f"Vehicles: {self.vehicle_count}", (w - 220, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1, cv2.LINE_AA)

        # Convert to QImage
        rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.image_label.setPixmap(QPixmap.fromImage(q_img))

        # Update footer
        self.fps_label.setText(f"FPS: {self.fps:.1f}")
        self.count_label.setText(f"Vehicles: {self.vehicle_count}")

        self.annotated_frame = annotated_frame

    # -------------------------------------------------
    # Themes
    # -------------------------------------------------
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

    # -------------------------------------------------
    # Fullscreen & Window Drag Support
    # -------------------------------------------------
    def toggle_fullscreen(self):
        if not self.is_fullscreen:
            self.showFullScreen()
            self.full_button.setText("❐")  # change icon to exit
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

    # -------------------------------------------------
    # Cleanup
    # -------------------------------------------------
    def closeEvent(self, event):
        self.stop_detection()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VehicleDetectionApp()
    window.show()
    sys.exit(app.exec_())

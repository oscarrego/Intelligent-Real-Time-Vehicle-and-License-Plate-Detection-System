# main.py
import sys
import cv2
import numpy as np
import os
from PyQt5.QtWidgets import (
    QApplication, QLabel, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QProgressBar, QTabWidget, QTableWidget,
    QTableWidgetItem, QStackedLayout, QSizePolicy
)
from PyQt5.QtGui import QImage, QPixmap, QFont
from PyQt5.QtCore import QTimer, Qt
from tensorflow.keras.models import load_model
import database
from datetime import datetime

# Load model and classes
model = load_model("vehicle_model.keras")
class_names = ['airplane', 'boat', 'car', 'motorcycle', 'truck']

# Connect to DroidCam
cap = cv2.VideoCapture("http://xxx.xxx.xx.xxx:xxxx/video")
if not cap.isOpened():
    print("❌ Could not open video stream!")
    exit()

# Ensure captures folder exists
if not os.path.exists("captures"):
    os.makedirs("captures")


class VehicleApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Real-Time Vehicle Detection")
        self.setGeometry(100, 50, 900, 650)
        self.setStyleSheet("background-color: #1e1e1e; color: white;")

        # Prevent window from auto-expanding
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(5, 5, 5, 5)
        self.setLayout(main_layout)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab { background: #2e2e2e; color: black; padding: 8px; min-width: 120px; }
            QTabBar::tab:selected { background: #00cc44; color: black; }
            QTabWidget::pane { border: none; }
        """)
        main_layout.addWidget(self.tabs)

        # LIVE PREVIEW TAB
        self.live_tab = QWidget()
        self.live_layout = QVBoxLayout()
        self.live_layout.setContentsMargins(0, 0, 0, 0)
        self.live_tab.setLayout(self.live_layout)
        self.tabs.addTab(self.live_tab, "Live Preview")

        # VIDEO CONTAINER (fixed 16:9)
        self.video_container = QWidget()
        self.video_container.setMinimumSize(900, 500)
        self.video_container.setMaximumSize(900, 500)

        self.video_stack = QStackedLayout(self.video_container)
        self.video_stack.setStackingMode(QStackedLayout.StackAll)

        # Video frame
        self.video_frame = QLabel()
        self.video_frame.setAlignment(Qt.AlignCenter)
        self.video_frame.setStyleSheet("background-color: black;")
        self.video_stack.addWidget(self.video_frame)

        # Text overlay
        self.pred_label = QLabel("<b>No vehicle detected</b>")
        self.pred_label.setFont(QFont("Consolas", 22))
        self.pred_label.setStyleSheet("color: #00ff00; padding: 20px;")
        self.pred_label.setAlignment(Qt.AlignBottom | Qt.AlignLeft)
        self.video_stack.addWidget(self.pred_label)

        self.live_layout.addWidget(self.video_container)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar { background-color: #2e2e2e; height: 18px; border-radius: 5px; }
            QProgressBar::chunk { background-color: red; border-radius: 5px; }
        """)
        self.live_layout.addWidget(self.progress_bar)

        # LOG TAB
        self.log_tab = QWidget()
        self.log_layout = QVBoxLayout()
        self.log_tab.setLayout(self.log_layout)
        self.tabs.addTab(self.log_tab, "Captured Screenshots")

        self.log_table = QTableWidget()
        self.log_layout.addWidget(self.log_table)

        # BUTTONS
        button_layout = QHBoxLayout()
        main_layout.addLayout(button_layout)

        self.running = True

        self.toggle_button = QPushButton("⏸ Pause Detection")
        self.toggle_button.clicked.connect(self.toggle_detection)
        button_layout.addWidget(self.toggle_button)

        self.capture_button = QPushButton("📸 Capture Screenshot")
        self.capture_button.clicked.connect(self.capture_screenshot)
        button_layout.addWidget(self.capture_button)

        self.exit_button = QPushButton("❌ Exit")
        self.exit_button.clicked.connect(self.close)
        button_layout.addWidget(self.exit_button)

        # TIMER
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

        self.load_log_table()

    def toggle_detection(self):
        self.running = not self.running
        self.toggle_button.setText("▶ Resume Detection" if not self.running else "⏸ Pause Detection")

    def update_frame(self):
        ret, frame = cap.read()
        if not ret:
            return

        display_frame = frame.copy()
        predicted_class = None
        confidence = 0.0

        if self.running:
            img = cv2.resize(frame, (128, 128))
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img_array = np.expand_dims(img / 255.0, axis=0)

            predictions = model.predict(img_array, verbose=0)
            confidence = float(np.max(predictions[0]))

            if confidence > 0.5:
                predicted_class = class_names[np.argmax(predictions[0])]
                label_text = f"{predicted_class} ({confidence:.2f})"
            else:
                label_text = "No vehicle detected"

            self.pred_label.setText(f"<b>{label_text}</b>")
            self.progress_bar.setValue(int(confidence * 100))

        # Draw small overlay on frame
        if predicted_class:
            cv2.putText(display_frame, label_text, (10, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Convert to QImage
        frame_rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        qt_img = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)

        # FILL SCREEN — NO BLACK BARS — NO RESIZING WINDOW
        pix = QPixmap.fromImage(qt_img).scaled(
            self.video_container.size(),
            Qt.KeepAspectRatioByExpanding,
            Qt.SmoothTransformation
        )
        self.video_frame.setPixmap(pix)

    def capture_screenshot(self):
        ret, frame = cap.read()
        if not ret:
            return

        img_name = f"captures/capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        cv2.imwrite(img_name, frame)

        detected = self.pred_label.text().replace("<b>", "").replace("</b>", "")
        if "(" in detected:
            cls = detected.split("(")[0].strip()
            conf = float(detected.split("(")[1][:-1])
        else:
            cls, conf = "Unknown", 0.0

        database.save_capture(cls, conf, img_name)
        self.load_log_table()

    def load_log_table(self):
        rows = database.get_captures()
        self.log_table.setRowCount(len(rows))
        self.log_table.setColumnCount(5)
        self.log_table.setHorizontalHeaderLabels(
            ["ID", "Class", "Confidence", "Timestamp", "Image Path"]
        )

        for i, r in enumerate(rows):
            self.log_table.setItem(i, 0, QTableWidgetItem(str(r[0])))
            self.log_table.setItem(i, 1, QTableWidgetItem(str(r[1])))
            self.log_table.setItem(i, 2, QTableWidgetItem(str(r[2])))
            self.log_table.setItem(i, 3, QTableWidgetItem(str(r[3])))
            self.log_table.setItem(i, 4, QTableWidgetItem(str(r[4])))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VehicleApp()
    window.show()
    sys.exit(app.exec_())

# app/detect_window.py

import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

import cv2

from PyQt6.QtCore import QEvent, QSize, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from src import theme_manager
from src.app_identity import apply_window_icon
from src.icon_loader import load_icon
from src import settings_manager
from src.settings_manager import get_setting
from src.utils import bgr_to_qimage, draw_plate_box, draw_vehicle_box, save_snapshot
from src.window_utils import (
    configure_operational_workspace,
    enforce_maximized,
    show_operational_workspace,
)


try:
    import psutil
except Exception:  # pragma: no cover - optional runtime dependency
    psutil = None


DEBUG_MODE = False


class DetectionWorker(QThread):
    frame_ready = pyqtSignal(object)
    status = pyqtSignal(str)
    fps = pyqtSignal(float)
    latency = pyqtSignal(float)
    count = pyqtSignal(int)
    plate_count = pyqtSignal(int)
    ocr_text = pyqtSignal(str)

    def __init__(self, detector, database, parent=None):
        super().__init__(parent)

        self.camera_url = get_setting("camera_url", 0)
        self.target_interval = self._target_interval_from_settings()
        # OCR starts disabled for every DetectWindow session. The button enables
        # it explicitly and the detector is synchronized below.
        self.ocr_enabled = False

        self.detector = detector
        if self.detector is not None:
            try:
                if hasattr(self.detector, "set_ocr_enabled"):
                    self.detector.set_ocr_enabled(self.ocr_enabled)
            except Exception:
                traceback.print_exc()

        self.db = database
        self.cap = None
        self._running = False

        self.fail_count = 0
        self.fail_limit = 10
        self.reconnect_delay = 1.0

        self.seg_lock = {
            "s1": {"value": None, "last": None, "count": 0},
            "s2": {"value": None, "last": None, "count": 0},
            "s3": {"value": None, "last": None, "count": 0},
            "s4": {"value": None, "last": None, "count": 0},
        }
        self.seg_required = 3

        self._recent_saves = {}
        self._dedup_interval = 5.0

    def _target_interval_from_settings(self):
        try:
            fps = max(1, min(60, int(get_setting("target_fps", 20))))
        except Exception:
            fps = 20
        return 1.0 / float(fps)

    def _capture_source(self, source):
        try:
            if isinstance(source, str) and source.isdigit():
                return int(source)
        except Exception:
            pass
        return source

    def split_segments(self, text):
        if not text or len(text) < 6:
            return None
        return text[0:2], text[2:4], text[4:6], text[6:]

    def valid_segment(self, seg, type_):
        if seg is None:
            return False
        return seg.isalpha() if type_ == "letters" else seg.isdigit()

    def reset_ocr(self):
        for key in self.seg_lock:
            self.seg_lock[key] = {"value": None, "last": None, "count": 0}

    def set_ocr_state(self, state: bool):
        self.ocr_enabled = bool(state)
        try:
            if self.detector is not None and hasattr(self.detector, "set_ocr_enabled"):
                self.detector.set_ocr_enabled(self.ocr_enabled)
        except Exception:
            traceback.print_exc()

    def set_camera_source(self, source):
        self.camera_url = source

    def stop(self):
        self._running = False
        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass
        self.wait(2000)

    def _should_save_plate(self, plate_text: str, conf: float, vehicle_class: int) -> bool:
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
            return False

        self._recent_saves[key] = now

        if len(self._recent_saves) > 500:
            cutoff = now - (self._dedup_interval * 3)
            for old_key, saved_at in list(self._recent_saves.items()):
                if saved_at < cutoff:
                    self._recent_saves.pop(old_key, None)

        return True

    def run(self):
        if self.detector is None:
            self.status.emit("error:detector")
            return

        self.target_interval = self._target_interval_from_settings()

        cap_src = self._capture_source(self.camera_url)

        self.cap = cv2.VideoCapture(cap_src)
        if not self.cap.isOpened():
            self.status.emit("error:camera")
            return

        self._running = True
        last_reconnect = False

        while self._running:
            start = time.time()
            desired_src = self._capture_source(self.camera_url)
            if desired_src != cap_src:
                try:
                    if self.cap and self.cap.isOpened():
                        self.cap.release()
                except Exception:
                    pass
                cap_src = desired_src
                self.cap = cv2.VideoCapture(cap_src)
                if not self.cap.isOpened():
                    self.status.emit("error:camera")
                    time.sleep(self.reconnect_delay)
                    continue
                self.status.emit("Camera source updated")

            try:
                ret, frame = self.cap.read()
            except Exception:
                ret = False

            if not ret:
                self.fail_count += 1

                if self.fail_count < self.fail_limit:
                    time.sleep(0.001)
                    continue

                self.status.emit("Reconnecting camera")
                last_reconnect = True

                try:
                    if self.cap and self.cap.isOpened():
                        self.cap.release()
                except Exception:
                    pass

                time.sleep(self.reconnect_delay)
                self.cap = cv2.VideoCapture(cap_src)
                self.fail_count = 0
                continue

            if last_reconnect:
                self.status.emit("Camera connected")
                last_reconnect = False

            self.fail_count = 0

            original = frame.copy()
            annotated = frame.copy()

            try:
                vehicles = self.detector.detect_vehicles(original) or []
            except Exception:
                vehicles = []
                traceback.print_exc()

            plates = []

            if len(vehicles) == 0:
                self.reset_ocr()

            for vehicle in vehicles:
                try:
                    x1, y1, x2, y2 = vehicle["xyxy"]
                    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
                    crop = original[y1:y2, x1:x2]

                    if crop.size == 0:
                        continue

                    try:
                        plate_list = self.detector.detect_plates_in_crop(crop) or []
                    except Exception:
                        traceback.print_exc()
                        plate_list = []

                    if not plate_list:
                        continue

                    best_plate = max(plate_list, key=lambda plate: plate.get("conf", 0))
                    px1, py1, px2, py2 = best_plate["xyxy"]

                    fx1, fy1 = int(x1 + px1), int(y1 + py1)
                    fx2, fy2 = int(x1 + px2), int(y1 + py2)

                    height, width = original.shape[:2]
                    fx1, fy1 = max(0, fx1), max(0, fy1)
                    fx2, fy2 = min(width, fx2), min(height, fy2)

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
                            display_text = raw
                            self.ocr_text.emit(raw)

                            conf_val = best_plate.get("conf", 0.0)
                            vehicle_cls = vehicle.get("cls", -1)
                            vehicle_name = self.detector.vehicle_model.names.get(
                                vehicle_cls,
                                "UNKNOWN",
                            )

                            if self._should_save_plate(raw, conf_val, vehicle_cls):
                                final_text = raw
                                try:
                                    if self.db is not None:
                                        self.db.save_plate_history(
                                            -1,
                                            final_text,
                                            conf_val,
                                            vehicle_name,
                                            original,
                                            plate_crop,
                                        )
                                except Exception:
                                    traceback.print_exc()

                    plates.append(
                        {
                            "xyxy": (fx1, fy1, fx2, fy2),
                            "text": final_text,
                            "display": display_text,
                        }
                    )
                except Exception:
                    traceback.print_exc()
                    continue

            try:
                for vehicle in vehicles:
                    try:
                        draw_vehicle_box(
                            annotated,
                            vehicle["xyxy"],
                            f"{self.detector.vehicle_model.names[vehicle['cls']]}",
                        )
                    except Exception:
                        traceback.print_exc()

                for plate in plates:
                    draw_plate_box(annotated, plate["xyxy"])

                    if plate.get("display"):
                        cv2.putText(
                            annotated,
                            plate["display"],
                            (plate["xyxy"][0], max(20, plate["xyxy"][1] - 5)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.75,
                            (0, 255, 255),
                            2,
                        )
            except Exception:
                traceback.print_exc()

            dt = time.time() - start
            fps_val = 1.0 / dt if dt > 0 else 0.0

            try:
                self.fps.emit(fps_val)
                self.latency.emit(dt * 1000.0)
                self.count.emit(len(vehicles))
                self.plate_count.emit(len(plates))
                self.frame_ready.emit(annotated.copy())
            except Exception:
                traceback.print_exc()

            sleep_t = self.target_interval - dt
            if sleep_t > 0:
                time.sleep(sleep_t)

        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass

        self.status.emit("stopped")


def _refresh_style(widget):
    try:
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()
    except Exception:
        pass


def _format_duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


class MetricBar(QWidget):
    def __init__(self, label: str, parent=None):
        super().__init__(parent)

        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(10)
        layout.setVerticalSpacing(4)

        self.label = QLabel(label)
        self.label.setObjectName("MetricLabel")
        self.value_label = QLabel("N/A")
        self.value_label.setObjectName("MetricValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)

        layout.addWidget(self.label, 0, 0)
        layout.addWidget(self.value_label, 0, 1)
        layout.addWidget(self.bar, 1, 0, 1, 2)

    def set_value(self, value, display=None, state=None):
        if value is None:
            self.value_label.setText(display or "N/A")
            self.bar.setValue(0)
            self.bar.setProperty("state", "idle")
        else:
            bounded = max(0, min(100, int(round(float(value)))))
            self.value_label.setText(display or f"{bounded}%")
            self.bar.setValue(bounded)
            self.bar.setProperty("state", state or self._state_for_value(bounded))
        _refresh_style(self.bar)

    @staticmethod
    def _state_for_value(value):
        if value >= 86:
            return "bad"
        if value >= 70:
            return "warn"
        return "good"


class StatusLine(QWidget):
    def __init__(self, label: str, value: str = "-", parent=None):
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.label = QLabel(label)
        self.label.setObjectName("MetaLabel")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("MetaValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        layout.addWidget(self.label)
        layout.addStretch()
        layout.addWidget(self.value_label)

    def set_value(self, value: str):
        self.value_label.setText(value)


class SystemTelemetry:
    def __init__(self):
        self._gpu_value = None
        self._gpu_checked_at = 0.0
        self._nvidia_smi = shutil.which("nvidia-smi")
        if psutil is not None:
            try:
                psutil.cpu_percent(interval=None)
            except Exception:
                pass

    def sample(self):
        cpu = None
        ram = None

        if psutil is not None:
            try:
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
            except Exception:
                cpu = None
                ram = None

        return {
            "cpu": cpu,
            "ram": ram,
            "gpu": self._sample_gpu(),
        }

    def _sample_gpu(self):
        if not self._nvidia_smi:
            return None

        now = time.monotonic()
        if now - self._gpu_checked_at < 8.0:
            return self._gpu_value

        self._gpu_checked_at = now
        flags = 0
        if sys.platform.startswith("win"):
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        try:
            output = subprocess.check_output(
                [
                    self._nvidia_smi,
                    "--query-gpu=utilization.gpu",
                    "--format=csv,noheader,nounits",
                ],
                stderr=subprocess.DEVNULL,
                timeout=0.35,
                creationflags=flags,
                text=True,
            )
            first = output.strip().splitlines()[0]
            self._gpu_value = float(first)
        except Exception:
            self._gpu_value = None

        return self._gpu_value


class DetectWindow(QWidget):
    ICON_SIZE = QSize(21, 21)

    def __init__(self, detector, database, parent=None):
        super().__init__(parent)

        self.setObjectName("LiveMonitor")
        apply_window_icon(self)
        configure_operational_workspace(self)
        self.detector = detector
        self.database = database
        self.camera_url = get_setting("camera_url", 0)
        self.video_path = None
        self.latest_frame = None
        self._fullscreen = False
        self._started_at = time.monotonic()
        self._last_fps = 0.0
        self._last_latency_ms = 0.0
        self._vehicle_count = 0
        self._plate_count = 0
        self._latest_ocr = "-"
        self._frame_size = "-"
        self._telemetry = SystemTelemetry()

        self.setWindowTitle("Live Monitor | Sentinel")
        self.setMinimumSize(1060, 660)

        self.worker = DetectionWorker(detector, database)

        self.init_ui()
        self.connect_signals()
        self.update_icons()
        self.update_ocr_button()
        self.update_theme()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()

        self.telemetry_timer = QTimer(self)
        self.telemetry_timer.timeout.connect(self.update_telemetry)
        self.telemetry_timer.start(1000)
        self.update_telemetry()

        theme_manager.register_widget(self)
        settings_manager.register_settings_listener(self.on_runtime_settings_changed)

    def center_window(self):
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def show_workspace(self):
        show_operational_workspace(self)

    def showEvent(self, event):
        super().showEvent(event)
        enforce_maximized(self)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            QTimer.singleShot(0, lambda: enforce_maximized(self))

    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        content = QHBoxLayout()
        content.setSpacing(14)
        root.addLayout(content, stretch=1)

        self.video_panel = QFrame()
        self.video_panel.setObjectName("VideoPanel")
        video_layout = QVBoxLayout(self.video_panel)
        video_layout.setContentsMargins(14, 12, 14, 14)
        video_layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(10)
        title_stack = QVBoxLayout()
        title_stack.setSpacing(2)
        self.monitor_title = QLabel("Live ALPR Monitor")
        self.monitor_title.setObjectName("SectionTitle")
        self.video_hint = QLabel("Realtime annotated stream")
        self.video_hint.setObjectName("SectionHint")
        title_stack.addWidget(self.monitor_title)
        title_stack.addWidget(self.video_hint)
        header.addLayout(title_stack)
        header.addStretch()

        self.fullscreen_btn = QToolButton()
        self.fullscreen_btn.setObjectName("IconButton")
        self.fullscreen_btn.setToolTip("Focus video panel")
        self.fullscreen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fullscreen_btn.setIconSize(self.ICON_SIZE)
        self.fullscreen_btn.clicked.connect(self.toggle_fullscreen_mode)
        header.addWidget(self.fullscreen_btn)
        video_layout.addLayout(header)

        self.image_label = QLabel("Camera idle")
        self.image_label.setObjectName("VideoSurface")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(620, 420)
        self.image_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.image_label.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        video_layout.addWidget(self.image_label, stretch=1)

        self.control_strip = QFrame()
        self.control_strip.setObjectName("ControlStrip")
        controls = QHBoxLayout(self.control_strip)
        controls.setContentsMargins(10, 8, 10, 8)
        controls.setSpacing(8)

        self.video_btn = QPushButton("Select Video")
        self.start_btn = QPushButton("Start")
        self.stop_btn = QPushButton("Stop")
        self.snap_btn = QPushButton("Snapshot")
        self.ocr_btn = QPushButton()
        self.ocr_btn.setObjectName("OcrToggle")
        self.ocr_btn.setFixedWidth(112)
        self.ocr_btn.clicked.connect(self.toggle_ocr)

        for btn in (self.video_btn, self.start_btn, self.stop_btn, self.snap_btn, self.ocr_btn):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setIconSize(self.ICON_SIZE)

        self.status_label = QLabel("Idle")
        self.status_label.setObjectName("StatusPill")
        self.status_label.setProperty("state", "idle")

        controls.addWidget(self.video_btn)
        controls.addWidget(self.start_btn)
        controls.addWidget(self.stop_btn)
        controls.addWidget(self.snap_btn)
        controls.addWidget(self.ocr_btn)
        controls.addStretch()
        controls.addWidget(self.status_label)
        video_layout.addWidget(self.control_strip)

        self.video_btn.clicked.connect(self.select_video)
        self.start_btn.clicked.connect(self.start_detection)
        self.stop_btn.clicked.connect(self.stop_detection)
        self.snap_btn.clicked.connect(self.save_snapshot)

        self.side_panel = QWidget()
        self.side_panel.setMinimumWidth(390)
        self.side_panel.setMaximumWidth(520)
        side_layout = QVBoxLayout(self.side_panel)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(12)

        self.plate_panel = self.create_panel("Latest recognition")
        plate_layout = self.plate_panel.layout()
        self.plate_readout = QFrame()
        self.plate_readout.setObjectName("PlateReadout")
        plate_readout_layout = QVBoxLayout(self.plate_readout)
        plate_readout_layout.setContentsMargins(14, 12, 14, 12)
        self.plate_text_label = QLabel("-")
        self.plate_text_label.setObjectName("PlateText")
        self.plate_text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        plate_readout_layout.addWidget(self.plate_text_label)
        plate_layout.addWidget(self.plate_readout)
        self.ocr_state_line = StatusLine("OCR state", "Disabled")
        self.inference_state_line = StatusLine("Inference", "Idle")
        plate_layout.addWidget(self.ocr_state_line)
        plate_layout.addWidget(self.inference_state_line)

        self.system_panel = self.create_panel("Global parameters")
        system_layout = self.system_panel.layout()
        self.cpu_bar = MetricBar("CPU load")
        self.ram_bar = MetricBar("RAM usage")
        self.gpu_bar = MetricBar("GPU usage")
        system_layout.addWidget(self.cpu_bar)
        system_layout.addWidget(self.ram_bar)
        system_layout.addWidget(self.gpu_bar)
        self.clock_line = StatusLine("System time", "--:--:--")
        self.uptime_line = StatusLine("Software uptime", "00:00")
        system_layout.addWidget(self.clock_line)
        system_layout.addWidget(self.uptime_line)

        self.pipeline_panel = self.create_panel("Selected ALPR runtime")
        pipeline_layout = self.pipeline_panel.layout()
        self.fps_bar = MetricBar("Stream FPS")
        self.latency_bar = MetricBar("Latency")
        pipeline_layout.addWidget(self.fps_bar)
        pipeline_layout.addWidget(self.latency_bar)
        self.camera_state_line = StatusLine("Camera state", "Idle")
        self.vehicle_count_line = StatusLine("Vehicles", "0")
        self.plate_count_line = StatusLine("Plate candidates", "0")
        self.frame_size_line = StatusLine("Frame size", "-")
        pipeline_layout.addWidget(self.camera_state_line)
        pipeline_layout.addWidget(self.vehicle_count_line)
        pipeline_layout.addWidget(self.plate_count_line)
        pipeline_layout.addWidget(self.frame_size_line)

        self.source_panel = self.create_panel("Source and storage")
        source_layout = self.source_panel.layout()
        self.source_line = StatusLine("Active source", self._source_display())
        self.model_line = StatusLine("Current model", self._model_display())
        self.db_line = StatusLine("Database", "Ready" if self.database else "Unavailable")
        self.queue_line = StatusLine("Async queue", "0")
        source_layout.addWidget(self.source_line)
        source_layout.addWidget(self.model_line)
        source_layout.addWidget(self.db_line)
        source_layout.addWidget(self.queue_line)

        side_layout.addWidget(self.plate_panel)
        side_layout.addWidget(self.system_panel)
        side_layout.addWidget(self.pipeline_panel)
        side_layout.addWidget(self.source_panel)
        side_layout.addStretch()

        content.addWidget(self.video_panel, stretch=6)
        content.addWidget(self.side_panel, stretch=5)

    def create_panel(self, title: str) -> QFrame:
        panel = QFrame()
        panel.setObjectName("MetricPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(9)

        title_label = QLabel(title)
        title_label.setObjectName("SectionTitle")
        layout.addWidget(title_label)

        separator = QFrame()
        separator.setObjectName("Separator")
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Plain)
        layout.addWidget(separator)

        return panel

    def connect_signals(self):
        self.worker.frame_ready.connect(self.on_frame)
        self.worker.status.connect(self.on_status)
        self.worker.fps.connect(self.on_fps)
        self.worker.latency.connect(self.on_latency)
        self.worker.count.connect(self.on_vehicle_count)
        self.worker.plate_count.connect(self.on_plate_count)
        self.worker.ocr_text.connect(self.on_ocr_text)

    def update_theme(self, *_):
        try:
            from src.win_effects import apply_win11_effects

            apply_win11_effects(int(self.winId()), dark=theme_manager.current_theme == "DARK")
        except Exception:
            pass
        self.update_icons()
        self.update_ocr_button()
        _refresh_style(self.status_label)

    def on_runtime_settings_changed(self, runtime_settings):
        self.camera_url = runtime_settings.get("camera_url", self.camera_url)
        if not self.video_path:
            self.worker.set_camera_source(self.camera_url)
            self.source_line.set_value(self._source_display())
        self.worker.target_interval = self.worker._target_interval_from_settings()
        self.update_telemetry()

    def update_icons(self):
        try:
            self.video_btn.setIcon(load_icon("folder-open", self.ICON_SIZE))
            self.start_btn.setIcon(load_icon("play-circle", self.ICON_SIZE))
            self.stop_btn.setIcon(load_icon("stop-circle", self.ICON_SIZE))
            self.snap_btn.setIcon(load_icon("camera", self.ICON_SIZE))
            fullscreen_icon = "minimize" if self._fullscreen else "maximize"
            self.fullscreen_btn.setIcon(load_icon(fullscreen_icon, self.ICON_SIZE))
        except Exception:
            pass

    def update_ocr_button(self):
        if getattr(self.worker, "ocr_enabled", False):
            self.ocr_btn.setText("OCR ON")
            self.ocr_btn.setProperty("state", "on")
            self.ocr_state_line.set_value("Enabled")
        else:
            self.ocr_btn.setText("OCR OFF")
            self.ocr_btn.setProperty("state", "off")
            self.ocr_state_line.set_value("Disabled")
        _refresh_style(self.ocr_btn)

    def toggle_ocr(self):
        new_state = not getattr(self.worker, "ocr_enabled", False)
        try:
            self.worker.set_ocr_state(new_state)
        except Exception:
            traceback.print_exc()
        self.update_ocr_button()

    def set_status(self, text: str, state: str = "idle"):
        self.status_label.setText(text)
        self.status_label.setProperty("state", state)
        _refresh_style(self.status_label)

    def update_clock(self):
        self.clock_line.set_value(datetime.now().strftime("%H:%M:%S"))
        self.uptime_line.set_value(_format_duration(time.monotonic() - self._started_at))

    def update_telemetry(self):
        sample = self._telemetry.sample()
        self.cpu_bar.set_value(sample.get("cpu"))
        self.ram_bar.set_value(sample.get("ram"))
        gpu = sample.get("gpu")
        self.gpu_bar.set_value(gpu, "N/A" if gpu is None else f"{gpu:.0f}%")

        fps_percent = min(100.0, (self._last_fps / max(1.0, 1.0 / self.worker.target_interval)) * 100.0)
        self.fps_bar.set_value(fps_percent, f"{self._last_fps:.1f} FPS", "good")

        latency = self._last_latency_ms
        latency_percent = min(100.0, latency / 2.0)
        state = "good" if latency < 80 else "warn" if latency < 160 else "bad"
        self.latency_bar.set_value(latency_percent, f"{latency:.0f} ms", state)

        self.source_line.set_value(self._source_display())
        self.model_line.set_value(self._model_display())
        self.db_line.set_value("Ready" if self.database else "Unavailable")
        self.queue_line.set_value(str(self._db_queue_size()))

    def _db_queue_size(self):
        try:
            return self.database.writer.queue.qsize()
        except Exception:
            return 0

    def _source_display(self):
        source = self.video_path if self.video_path else self.camera_url
        try:
            if isinstance(source, (str, Path)):
                source_str = str(source)
                if len(source_str) > 34:
                    return "..." + source_str[-31:]
                return Path(source_str).name if Path(source_str).suffix else source_str
        except Exception:
            pass
        return str(source)

    def _model_display(self):
        for attr in ("vehicle_model_path", "model_path"):
            value = getattr(self.detector, attr, None)
            if value:
                return Path(str(value)).name
        value = get_setting("vehicle_model_path", "vehicle model")
        return Path(str(value)).name

    def select_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video File",
            "",
            "Video Files (*.mp4 *.avi *.mov *.mkv)",
        )

        if not path:
            return

        self.video_path = path
        self.set_status(f"Video loaded: {Path(path).name}", "good")
        self.source_line.set_value(self._source_display())

    def start_detection(self):
        if self.worker.isRunning():
            return

        if self.video_path:
            self.worker.camera_url = self.video_path
        else:
            self.camera_url = get_setting("camera_url", self.camera_url)
            self.worker.camera_url = self.camera_url

        self.worker.target_interval = self.worker._target_interval_from_settings()
        self.worker.start()
        self.set_status("Running", "good")
        self.camera_state_line.set_value("Opening")
        self.inference_state_line.set_value("Active")

    def stop_detection(self):
        if self.worker.isRunning():
            self.set_status("Stopping", "warn")
            self.worker.stop()
        else:
            self.set_status("Stopped", "idle")
        self.camera_state_line.set_value("Stopped")
        self.inference_state_line.set_value("Idle")

    def on_status(self, msg):
        if msg == "error:camera":
            QMessageBox.critical(self, "Camera Error", "Cannot open camera.")
            self.set_status("Camera error", "bad")
            self.camera_state_line.set_value("Error")
            self.inference_state_line.set_value("Idle")
            return
        if msg == "error:detector":
            QMessageBox.critical(self, "Detector Error", "Detection model not loaded.")
            self.set_status("Detector missing", "bad")
            self.inference_state_line.set_value("Missing")
            return

        lower = msg.lower()
        if lower.startswith("reconnecting"):
            self.set_status("Reconnecting", "warn")
            self.camera_state_line.set_value("Reconnecting")
        elif lower.startswith("camera source updated"):
            self.set_status("Source updated", "good")
            self.camera_state_line.set_value("Connected")
        elif lower.startswith("camera connected"):
            self.set_status("Running", "good")
            self.camera_state_line.set_value("Connected")
        elif lower.startswith("stopped"):
            self.set_status("Stopped", "idle")
            self.camera_state_line.set_value("Stopped")
            self.inference_state_line.set_value("Idle")
        else:
            self.set_status(msg, "idle")

    def on_fps(self, value):
        self._last_fps = float(value)

    def on_latency(self, value):
        self._last_latency_ms = float(value)

    def on_vehicle_count(self, count):
        self._vehicle_count = int(count)
        self.vehicle_count_line.set_value(str(count))

    def on_plate_count(self, count):
        self._plate_count = int(count)
        self.plate_count_line.set_value(str(count))

    def on_frame(self, frame):
        try:
            wm_text = "Sentinel 2025"
            font = cv2.FONT_HERSHEY_SIMPLEX
            scale = 0.6
            thickness = 2

            (tw, _), _ = cv2.getTextSize(wm_text, font, scale, thickness)
            x = frame.shape[1] - tw - 15
            y = frame.shape[0] - 15

            cv2.putText(frame, wm_text, (x + 2, y + 2), font, scale, (0, 0, 0), thickness + 1)
            cv2.putText(frame, wm_text, (x, y), font, scale, (255, 255, 255), thickness)

            self.latest_frame = frame
            self._frame_size = f"{frame.shape[1]} x {frame.shape[0]}"
            self.frame_size_line.set_value(self._frame_size)
            self.camera_state_line.set_value("Connected")

            qimg = bgr_to_qimage(frame)
            pix = QPixmap.fromImage(qimg)
            target_size = self.image_label.contentsRect().size()
            if not target_size.isValid() or target_size.width() <= 0:
                target_size = self.image_label.size()

            self.image_label.setPixmap(
                pix.scaled(
                    target_size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.FastTransformation,
                )
            )
        except Exception:
            traceback.print_exc()

    def on_ocr_text(self, text):
        self._latest_ocr = text or "-"
        self.plate_text_label.setText(self._latest_ocr)
        self.set_status(f"OCR: {self._latest_ocr}", "good")

    def save_snapshot(self):
        if self.latest_frame is None:
            QMessageBox.warning(self, "Error", "No frame available.")
            return

        try:
            fp = save_snapshot(self.latest_frame)
            self.set_status(f"Saved: {fp.name}", "good")
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Failed to save snapshot:\n{exc}")

    def toggle_fullscreen_mode(self):
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self.side_panel.hide()
            self.control_strip.hide()
            self.fullscreen_btn.setToolTip("Restore monitoring panels")
        else:
            self.side_panel.show()
            self.control_strip.show()
            self.fullscreen_btn.setToolTip("Focus video panel")
        enforce_maximized(self)
        self.update_icons()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self._fullscreen:
            self.toggle_fullscreen_mode()
            event.accept()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        try:
            if self.worker.isRunning():
                self.worker.stop()
        except Exception:
            pass
        theme_manager.unregister_widget(self)
        settings_manager.unregister_settings_listener(self.on_runtime_settings_changed)
        event.accept()

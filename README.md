# 🛡️ Sentinel: Real-Time Vehicle Detection & License Plate Recognition System

<div align="center">

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyQt6](https://img.shields.io/badge/GUI-PyQt6-green.svg)](https://www.riverbankcomputing.com/software/pyqt/)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-orange.svg)](https://github.com/ultralytics/ultralytics)
[![EasyOCR](https://img.shields.io/badge/OCR-EasyOCR-yellow.svg)](https://github.com/JaidedAI/EasyOCR)
[![Platform Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6.svg)](https://www.microsoft.com/windows)
[![GitHub Repository](https://img.shields.io/badge/GitHub-oscarrego%2FSentinel-181717.svg?logo=github)](https://github.com/oscarrego/Sentinel)

<p align="center">
  A high-performance, real-time desktop AI vision system for vehicle detection, license plate identification, and Optical Character Recognition (OCR). Powered by a dual-stage <b>YOLOv8</b> pipeline and <b>EasyOCR</b>, packaged inside an intuitive PyQt6 interface featuring native Windows 11 Mica visual effects and non-blocking asynchronous data logging.
</p>

---

### 🎬 Live Demo & Preview

<p align="center">
  <img src="assets/gif/sentinel.gif" alt="Sentinel Application Preview" width="850"/>
</p>

---

</div>

## 📑 Table of Contents
1. [Project Overview](#-project-overview)
2. [Key Features](#-key-features)
3. [System Architecture](#-system-architecture)
4. [Tech Stack](#-tech-stack)
5. [Directory Structure](#-directory-structure)
6. [Setup & Installation](#-setup--installation)
7. [Configuration & Settings](#-configuration--settings)
8. [API & Pipeline Details](#-api--pipeline-details)

---

## 🔭 Project Overview

**Sentinel** monitors live traffic video feeds (from IP cameras, RTSP streams, local video files, or USB webcams) to detect vehicles, pinpoint their license plates, and extract registration numbers on the fly. 

It runs entirely **on-device** for maximum privacy and low latency, utilizing multithreaded workers to prevent UI stuttering, and stores detection logs and captured frames in a local SQLite database. The modern PyQt6 user interface incorporates Windows 11 Mica materials, dynamic dark/light theme switching, and real-time hardware telemetry.

---

## ✨ Key Features

- **🚀 Dual-Stage YOLOv8 Vision Pipeline:**
  - **Stage 1 (Vehicle Detection):** Detects and classifies vehicles (cars, trucks, motorcycles, buses) across frames.
  - **Stage 2 (License Plate Localisation):** Crops detected vehicle regions and feeds them to a specialized license plate detector for high-precision bounding boxes.
- **🔤 Robust OCR Engine:** Integrates EasyOCR to extract alphanumeric characters from cropped plates, with validation logic and regular expression formatting for regional plate standards.
- **⚡ Asynchronous Multithreaded Architecture:** 
  - Offloads video capture and model inference into independent background worker threads.
  - Queues database writes through an `AsyncDBWriter` background thread to guarantee smooth 60 FPS GUI rendering.
- **🎨 Modern Windows 11 Interface:** Built on PyQt6 with native Mica translucent effects, custom SVG icons, system performance monitors (CPU, RAM, FPS), and full dark/light theme toggle.
- **🗄️ Records & Analytics Vault:** Dedicated search and history interface to inspect, filter, export, or delete historical detections alongside full-frame snapshots and cropped plate images.
- **⚙️ Dynamic In-App Settings:** Tweak camera URLs, detection confidence, IoU, inference size, and OCR thresholds directly from the UI without restarting.

---

## 🏛️ System Architecture

```mermaid
graph TD
    A[Camera Stream / IP Video / File] -->|OpenCV VideoCapture| B[Inference Worker Thread]
    B -->|Preprocess Frame| C[YOLOv8 Vehicle Model]
    C -->|Vehicle Bounding Box| D[YOLOv8 Plate Model]
    D -->|Plate Crop| E[EasyOCR Engine]
    E -->|Extracted Text| F[Validation & Normalization]
    F -->|Validated Event| G[PyQt6 UI Thread]
    F -->|Event Data & Images| H[Async SQLite DB Writer]
    H -->|Queue Insert| I[(detections.db)]
    G -->|Real-time Rendering| J[Main Dashboard / Live Monitor / Vault]
```

### Component Breakdown
- **Startup Controller (`run.py`):** Configures application identity (Windows User Model ID for taskbar grouping), loads themes and splash screen media, initializes background model warm-up, and starts the main application loop.
- **Detection & OCR Engine (`src/detector.py`, `src/ocr_reader.py`):** Handles model initialization (CUDA / CPU), inference pipelines, custom NMS filtering, text cleanup, and license plate format validation.
- **Database Subsystem (`app/database.py`):** Provides thread-safe asynchronous database logging via `AsyncDBWriter` to avoid disk I/O bottlenecks on the GUI thread.
- **GUI Windows (`app/`):**
  - [`main_window.py`](app/main_window.py): Central dashboard and launchpad.
  - [`detect_window.py`](app/detect_window.py): Live video stream monitor, bounding box overlay, telemetry, and recent detection sidebar.
  - [`history_window.py`](app/history_window.py): History archive viewer with search, filtration, and image inspection.
  - [`settings_window.py`](app/settings_window.py): Visual configuration manager for runtime options.
  - [`splash_screen.py`](app/splash_screen.py): Animated media/video splash screen displayed during model preloading.

---

## 🛠️ Tech Stack

| Domain | Technologies |
| :--- | :--- |
| **GUI Framework** | PyQt6 (v6.x) with custom styles & Windows 11 Mica integration |
| **Computer Vision** | OpenCV (`opencv-python`) |
| **Deep Learning** | PyTorch (`torch`, `torchvision`), Ultralytics YOLOv8 |
| **OCR Engine** | EasyOCR |
| **Database** | SQLite3 with thread-safe asynchronous queue writer |
| **System Diagnostics** | `psutil` (real-time CPU, RAM, and FPS monitoring) |
| **Build / Packaging Tool** | PyInstaller |
| **Operating System** | Windows 10 / Windows 11 (optimized for Win 11 native aesthetics) |

---

## 📁 Directory Structure

```text
Sentinel/
├── app/                       # GUI windows and database layer
│   ├── __init__.py
│   ├── database.py            # SQLite schema and Async DB Writer thread
│   ├── detect_window.py       # Live detection video feed, telemetry & overlay
│   ├── history_window.py      # Historical detection viewer & search
│   ├── image_viewer.py        # High-resolution image preview dialog
│   ├── login_window.py        # User authentication dialog
│   ├── main_window.py         # Primary control dashboard
│   ├── settings_window.py     # Configuration interface
│   └── splash_screen.py       # Animated intro splash screen
├── assets/                    # Graphical assets and resources
│   ├── gif/
│   │   └── sentinel.gif       # Application preview GIF
│   ├── icons/                 # SVG and ICO application icons
│   └── splash/                # Splash screen video/image media
├── models/                    # Pretrained YOLOv8 weights (.pt files)
│   ├── customlpr.pt           # License plate detection model
│   └── vehicle_yolov8s_best_v2.pt # Vehicle detection model
├── src/                       # Backend logic, helpers, and utilities
│   ├── app_assets.py          # Asset path resolver for dev & bundled builds
│   ├── app_identity.py        # Windows taskbar grouping registration
│   ├── config.py              # Configuration layer
│   ├── detector.py            # YOLOv8 inference wrapper
│   ├── ocr_reader.py          # EasyOCR pipeline and plate text parser
│   ├── settings_manager.py    # JSON settings persistence
│   ├── theme_manager.py       # Dynamic dark/light stylesheet manager
│   ├── win_effects.py         # Windows 11 Mica translucent window styling
│   └── window_utils.py        # Screen centering and window helper methods
├── detections/                # Auto-generated detection storage
│   ├── frames/                # Saved full-frame detection snapshots
│   └── plates/                # Saved cropped license plate images
├── detections.db              # Local SQLite database (auto-generated)
├── requirements.txt           # Python dependency requirements
├── run.py                     # Main application entry point
├── Sentinel.spec              # PyInstaller build specification
└── settings.json              # Application runtime configuration
```

---

## 🚀 Setup & Installation

### Prerequisites
- **Python 3.10+** (Python 3.10 or 3.11 recommended)
- **NVIDIA GPU with CUDA (Optional, Recommended):** For high-framerate real-time inference. Sentinel will automatically fall back to CPU if no CUDA GPU is detected.

### 1. Clone the Repository
```bash
git clone https://github.com/oscarrego/Sentinel.git
cd Sentinel
```

### 2. Create & Activate a Virtual Environment
```powershell
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
pip install PyQt6 easyocr PyInstaller
```

### 4. Verify Model Weights
Ensure model weights are located in the `models/` directory:
- `models/vehicle_yolov8s_best_v2.pt` (Vehicle detection model)
- `models/customlpr.pt` (License plate detection model)

### 5. Launch the Application
```bash
python run.py
```

---

## ⚙️ Configuration & Settings

Application settings are persisted in `settings.json` and can be adjusted through the in-app **Settings** window or edited manually:

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `camera_url` | String | `"0"` / Stream URL | RTSP/MJPEG stream link, video file path, or `0` for primary webcam. |
| `theme` | String | `"DARK"` | Active UI theme (`"DARK"` or `"LIGHT"`). |
| `target_fps` | Integer | `20` | Max inference frame rate target. |
| `ocr_enabled` | Boolean | `true` | Toggle EasyOCR license plate character recognition. |
| `ocr_confidence` | Float | `0.5` | Minimum confidence threshold for OCR character predictions. |
| `vehicle_model_path` | String | `"vehicle_yolov8s_best_v2.pt"` | Vehicle model file in `models/`. |
| `plate_model_path` | String | `"customlpr.pt"` | License plate model file in `models/`. |
| `conf_threshold` | Float | `0.25` | Confidence threshold for vehicle detection. |
| `iou_threshold` | Float | `0.45` | IoU threshold for Non-Maximum Suppression (NMS). |
| `max_vehicle_det` | Integer | `15` | Maximum simultaneous vehicles detected per frame. |
| `infer_size` | Integer | `640` | Input image resolution for YOLO inference. |
| `splash_media_path` | String | `"assets/splash/introt1.mp4"` | File path of the intro splash media. |
| `splash_media_mode` | String | `"auto"` | Splash screen mode (`"auto"`, `"image"`, `"gif"`, `"video"`). |

---

## 📡 API & Pipeline Details

Sentinel acts as a standalone client processing incoming feeds and managing local data:
1. **Video Streaming Input:** Interfaces via OpenCV `cv2.VideoCapture()` supporting RTSP, RTMP, HTTP MJPEG camera feeds, and USB webcams.
2. **YOLOv8 Inference Pipeline:** Performs batched/single-frame inference using PyTorch and Ultralytics YOLOv8 wrappers (`ultralytics.YOLO`), generating bounding box coordinates and classification labels.
3. **EasyOCR Character Inference:** Receives cropped plate images, executes optical character recognition, filters special characters, and matches syntax patterns.
4. **Asynchronous Local Storage:** Writes detections and metadata into SQLite asynchronously without locking the GUI event loop.

---

<div align="center">
  <sub>Built with ❤️ by <a href="https://github.com/oscarrego">Oscar Rego</a></sub>
</div>

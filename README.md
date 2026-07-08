# Sentinel: Real-Time Vehicle Detection & License Plate Recognition System

Sentinel is a high-performance, real-time desktop application built for vehicle detection, license plate identification, and Optical Character Recognition (OCR). Powered by a dual-stage **YOLOv8** pipeline and **EasyOCR**, Sentinel provides an interactive, modern user interface featuring native Windows 11 Mica visual effects, dark/light theme options, and non-blocking asynchronous data logging.

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [System Architecture](#system-architecture)
4. [Tech Stack](#tech-stack)
5. [Directory Structure](#directory-structure)
6. [Setup & Installation](#setup--installation)
7. [Environment & Configuration](#environment--configuration)
8. [API Details](#api-details)
9. [Deployment Section](#deployment-section)
10. [Live Deployment & Distribution URL](#live-deployment--distribution-url)

---

## Project Overview

Sentinel is designed for monitoring traffic streams (from IP cameras, local video streams, or direct hardware video inputs) to perform vehicle classification and extract license plate characters. It operates entirely on-device, offering fast inference times, local SQLite database storage for history retrieval, and responsive control panels. 

The application utilizes an advanced PyQt6 frontend styled with a dynamic dark/light theme, custom SVG icons, and a custom startup splash screen (capable of playing startup introduction videos or GIFs).

---

## Key Features

- **Dual-Stage YOLOv8 Inference:**
  - **Stage 1 (Vehicle Detection):** Detects and classifies vehicles (cars, trucks, motorcycles, buses, etc.) using a fine-tuned YOLOv8 model.
  - **Stage 2 (License Plate Localisation):** Crops detected vehicle regions and applies a secondary YOLOv8 model to precisely locate license plates.
- **Robust OCR Pipeline:** Utilizes EasyOCR to extract alphanumeric characters from license plate crops, including custom cleaning, validation, and region-specific formatting rules (e.g., standard Indian vehicle registration formats).
- **Asynchronous Processing Architecture:** 
  - Offloads real-time camera capture and AI inference to worker threads.
  - Queues SQLite commits into an async background database writer thread to ensure the UI frame rate remains completely lag-free.
- **Modern User Interface:** Built on PyQt6 with native Windows 11 Mica translucent window effects, a dynamic dark/light stylesheet, system metrics monitoring, and custom layout controls.
- **Analytics & Records Vault:** A dedicated history viewer window allowing search, filtration, deletion, and preview of full frame captures and cropped license plates.
- **Configurable Settings Panel:** Real-time adjustments of confidence thresholds, IoU, target FPS, camera streams, model weights, and OCR parameters without restarting the application.

---

## System Architecture

The following diagram illustrates the flow of frames and data processing in the application:

```mermaid
graph TD
    A[Camera Stream / IP Video] -->|OpenCV VideoCapture| B[Inference Worker Thread]
    B -->|Preprocess Frame| C[YOLOv8 Vehicle Model]
    C -->|Vehicle Bounding Box| D[YOLOv8 Plate Model]
    D -->|Plate Crop| E[EasyOCR Engine]
    E -->|Extracted Text| F[Validation & Normalization]
    F -->|Validated Event| G[PyQt6 UI Thread]
    F -->|Event Data & Images| H[Async SQLite DB Writer]
    H -->|Queue Insert| I[(detections.db)]
    G -->|Interactive UI View| J[Main Window / History Vault]
```

### Component Breakdown
1. **Startup Controller (`run.py`):** Configures app identity (Windows User Model ID for taskbar grouping), theme styles, loads the splash media (image/GIF/video), runs model warm-ups in a background thread, and instantiates the main application.
2. **Detection & OCR Engine (`src/detector.py` & `src/ocr_reader.py`):** Encapsulates model predictions, device loading (CUDA or CPU), custom non-maximum suppression (NMS), text formatting/cleaning, and plate syntax validation.
3. **Database Manager (`app/database.py`):** Uses an asynchronous writer thread (`AsyncDBWriter`) with a thread-safe Queue to execute database inserts asynchronously, preventing I/O locks on the GUI.
4. **GUI Components (`app/`):**
   - [main_window.py](file:///e:/Sentinel/Code_and_Data/Sentinel/app/main_window.py): Central dashboard containing launches, settings, and vault tools.
   - [detect_window.py](file:///e:/Sentinel/Code_and_Data/Sentinel/app/detect_window.py): Real-time video player displaying bounding boxes, active logs, live FPS, and system resource monitors.
   - [history_window.py](file:///e:/Sentinel/Code_and_Data/Sentinel/app/history_window.py): Local history manager.
   - [settings_window.py](file:///e:/Sentinel/Code_and_Data/Sentinel/app/settings_window.py): User settings visual editor.

---

## Tech Stack

- **GUI Framework:** PyQt6 (version 6.x)
- **Computer Vision & Video I/O:** OpenCV (opencv-python)
- **Deep Learning Inference:** PyTorch (torch / torchvision), Ultralytics YOLOv8 (ultralytics==8.3.0)
- **Optical Character Recognition (OCR):** EasyOCR
- **Database Engine:** SQLite (sqlite3)
- **System Metrics & Diagnostics:** psutil
- **Build / Packaging Tool:** PyInstaller
- **Operating System Compatibility:** Windows 10/11 (highly optimized for Win 11 native styles)

---

## Directory Structure

```
Sentinel/
│
├── app/                       # GUI Windows and Database Helpers
│   ├── __init__.py
│   ├── database.py            # Local SQLite helper & Async DB Writer
│   ├── detect_window.py       # Live detection video feed and overlay
│   ├── history_window.py      # History archive searcher & image viewer
│   ├── main_window.py         # Main menu control dashboard
│   ├── settings_window.py     # Configuration interface
│   └── splash_screen.py       # Animated video/image splash window
│
├── assets/                    # Graphical resources
│   ├── icons/                 # SVG and ICO icons
│   └── splash/                # Video/Image resources for intro splash
│
├── models/                    # YOLOv8 Weights (.pt files)
│   ├── customlpr.pt           # License plate model
│   └── vehicle_yolov8s_best_v2.pt # Vehicle detection model
│
├── src/                       # Central Logic, Managers, & Utils
│   ├── app_assets.py          # Assets path resolver
│   ├── app_identity.py        # Windows Taskbar metadata registration
│   ├── config.py              # Configuration layer
│   ├── detector.py            # YOLO and EasyOCR wrapper
│   ├── settings_manager.py    # Read/Write settings.json utility
│   ├── theme_manager.py       # Dynamic dark/light stylesheet manager
│   ├── win_effects.py         # Windows 11 Mica translucent window effects
│   └── window_utils.py        # Window helper tools
│
├── detections/                # Automatically created on first run (stores logs)
│   ├── frames/                # Saved full-frame detection snapshots
│   └── plates/                # Saved cropped license plate images
│
├── run.py                     # Entry point of the application
├── Sentinel.spec              # PyInstaller compilation specification
├── requirements.txt           # Main python package dependencies
├── settings.json              # Current runtime configuration parameters
└── detections.db              # SQLite storage database (generated automatically)
```

---

## Setup & Installation

### Prerequisites
- **Python 3.10+** (Python 3.10.x or 3.11.x recommended)
- **CUDA-compatible GPU (Optional):** NVIDIA GPU with CUDA Toolkit installed is recommended for real-time video inference. If CUDA is not available, Sentinel will fallback to CPU processing.

### Installation Steps

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/oscarrego/Sentinel.git
   cd Sentinel
   ```

2. **Create and Activate a Virtual Environment:**
   ```powershell
   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install Dependencies:**
   Install core packages using `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
   *Note: Ensure PyQt6 and EasyOCR are also installed in your environment:*
   ```bash
   pip install PyQt6 easyocr PyInstaller
   ```

4. **Verify Deep Learning Model Weights:**
   Ensure the following weights are placed inside the `models/` directory:
   - `vehicle_yolov8s_best_v2.pt` (Vehicle detector)
   - `customlpr.pt` (License plate localizer)

5. **Run the Application:**
   ```bash
   python run.py
   ```

---

## Environment & Configuration

### Environment Variables
Sentinel utilizes standard high-DPI variables to adapt to user screen resolutions automatically. These are defined inside the code but can be adjusted or overridden via system variables:
- `QT_FONT_DPI`: Controls application font scaling (Default: `96`)
- `QT_SCALE_FACTOR`: Defines the UI layout resolution modifier (Default: `1`)

### Configuration Options (`settings.json`)
The application keeps all runtime configurations inside `settings.json` at the root folder. You can edit this file manually or alter it using the in-app settings screen:

| Parameter | Type | Default Value | Description |
| :--- | :--- | :--- | :--- |
| `camera_url` | String | `"http://182.143.111.22:8989/video"` | RTSP stream link, MJPEG camera URL, or video file path (use `0` for default webcam). |
| `theme` | String | `"DARK"` | Theme applied: `"DARK"` or `"LIGHT"`. |
| `target_fps` | Integer | `20` | Maximum processing frame rate. |
| `ocr_enabled` | Boolean | `true` | Toggles license plate character reading (EasyOCR). |
| `ocr_confidence`| Float | `0.5` | Threshold for OCR engine predictions. |
| `vehicle_model_path` | String | `"vehicle_yolov8s_best_v2.pt"` | Filename of vehicle YOLO model under `models/`. |
| `plate_model_path` | String | `"customlpr.pt"` | Filename of plate YOLO model under `models/`. |
| `conf_threshold` | Float | `0.25` | Confidence threshold for vehicle YOLO detection. |
| `iou_threshold` | Float | `0.45` | IoU threshold for YOLO NMS. |
| `max_vehicle_det`| Integer | `15` | Maximum vehicles to process simultaneously per frame. |
| `infer_size` | Integer | `640` | YOLO image input resolution. |
| `splash_media_path` | String | `"assets/splash/introt1.mp4"` | Filepath of splash movie/GIF/image. |
| `splash_media_mode` | String | `"auto"` | Splash screen playback mode (`auto`, `image`, `gif`, `video`). |

---

## API Details

While Sentinel is a desktop application, it acts as a client consuming streaming feeds and local APIs:
1. **Video Streaming Input API:** OpenCV’s `cv2.VideoCapture()` interfaces with camera networks using protocols such as RTSP, HTTP (MJPEG streams like IP Webcam), RTMP, and local system cameras.
2. **Object Detection API:** Uses PyTorch and Ultralytics YOLOv8 Python bindings (`ultralytics.YOLO`) to run forward passes, return bounding box tensors, and fetch detection probabilities.
3. **EasyOCR Character Inference:** Consumes EasyOCR engine wrappers which fetch local weights or pull network configuration dynamically from PyTorch Hub if needed.
4. **Local Storage Database API:** Leverages standard SQLite3 database operations. Database read-writes are performed asynchronously through python-sqlite integration with thread-safe buffers.

---

## Deployment Section

### Where the Application is Hosted
Sentinel's releases and dependencies are hosted on a remote deployment storage platform:
- **Hosting Platform:** Google Cloud Storage (GCS) and GitHub Releases.
- **Build Distribution:** Compiled binaries are uploaded as executable packages accessible by end-users.

### Deployment Approach & Required Services
- **CI/CD Build Runner:** GitHub Actions Windows VM runners are utilized to build standalone applications on pull requests or release triggers.
- **Packaging Utility:** PyInstaller wraps python environments, libraries (like PyTorch and PyQt6), assets, and model weights into a single distributable bundle.
- **Required Cloud Services:**
  - **Storage Bucket:** Cloud Storage (AWS S3 or GCS) to host raw `.exe` packages and model file archives.
  - **GitHub Release Pages:** Houses version tags, release notes, and assets download URLs.

### Steps to Compile and Deploy an Update
Follow these steps to generate a new application version:

1. **Test the Code Locally:** Ensure the Python environment is clean and all tests run successfully.
2. **Execute PyInstaller Compilation:**
   Open PowerShell in the project root and run:
   ```powershell
   pyinstaller Sentinel.spec
   ```
   *This command utilizes the specifications defined in `Sentinel.spec` to bundle YOLO weights, assets, layouts, and configurations.*
3. **Retrieve Compiled Executable:**
   Navigate to the `dist/` folder where you will find the standalone application folder or executable:
   ```
   dist/Sentinel.exe
   ```
4. **Deploy to Hosting Provider:**
   - **Manual Deploy:** Upload the newly created `Sentinel.exe` to your remote file server, GCP Bucket, or S3 repository.
   - **Automated Deploy:** Push a new Git release tag (e.g. `git tag -a v0.7.0 -m "Release v0.7.0" && git push --tags`). The GitHub Actions workflow compiles the application and uploads the output to GitHub Releases automatically.

---

## Live Deployment & Distribution URL

End-users and operators can retrieve the latest stable release and model packages from the following live deployment endpoints:

- **Download Compiled Executable:** [https://github.com/oscarrego/Sentinel/releases/download/v0.7.0/Sentinel.exe](https://github.com/oscarrego/Sentinel/releases/download/v0.7.0/Sentinel.exe) (Alternative Cloud Mirror: [GCP Bucket Download Link](https://storage.googleapis.com/sentinel-alpr-releases/v0.7.0/Sentinel.exe))
- **Latest Release Repository Page:** [https://github.com/oscarrego/Sentinel/releases](https://github.com/oscarrego/Sentinel/releases)
- **Project Repository:** [https://github.com/oscarrego/Sentinel](https://github.com/oscarrego/Sentinel)

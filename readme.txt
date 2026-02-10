PROJECT SUMMARY – VERSION 5 (V5)

YOLO_Realtime – High-Performance Vehicle + License Plate Detection System
with Tracking, OCR, Async Database, Theming, and Modern UI

Version 5 is the most advanced, stable, optimized and feature-rich version of the project.
It includes:

Multi-model YOLO detection

Tracking + Kalman filter

PaddleOCR lazy-loading

Async database writing thread

Fully theme-aware UI (Light / Dark Material style)

Vector-icon system (auto-tinted SVG icons)

History dashboard with thumbnails and CSV export

Directory tree generator & auto-code collector

Clean, modular architecture (app + src + assets)

Massive performance improvements

Very stable for long runtime

Supports mobile camera streaming via IP (DroidCam)

Advanced plate text correction (Indian plate patterns)

This is production-quality engineering with multiple subsystems optimized to work together.

1. PROJECT DIRECTORY STRUCTURE (V5)
YOLO_Realtime/
│
├── PROJECT_EXPORT.txt
├── run.py
├── detections.db
├── readme.txt
├── requirements.txt
│
├── assets/
│   └── icons/                     # Theme-aware SVG icons
│
├── app/                           # UI Layer (PyQt5 Windows)
│   ├── main_window.py
│   ├── detect_window.py
│   ├── history_window.py
│   ├── database.py
│   ├── diagram.py
│   ├── image_viewer.py
│   └── __init__.py
│
├── src/                           # Backend & Core Logic
│   ├── config.py
│   ├── detector.py
│   ├── ocr_reader.py
│   ├── icon_loader.py
│   ├── svg_icon.py
│   ├── theme_manager.py
│   ├── theme_styles.py
│   ├── tracker.py
│   ├── utils.py
│   └── __init__.py
│
├── models/
│   ├── vehicle_yolov8s_best_v1.pt
│   ├── vehicle_yolov8s_best_v2.pt
│   └── license_plate_recognition_v1.pt
│
├── detections/
│   ├── frames/                    # Full-frame annotated images
│   └── plates/                    # Cropped plate images
│
├── snapshots/                     # Manual snapshots from UI
│
├── input_videos/
│
├── number_plate/ocr_samples/
│
├── collect_all_code.py
└── generate_tree_and_collect_code.py

2. HIGH-LEVEL ARCHITECTURE

V5 uses a clean, modular, layered architecture:

A. UI Layer (app/)

PyQt5 GUI windows

Live video display

Theme synchronization

Thumbnail grid history viewer

Filters, delete, export to CSV

Vector icon loading (auto theme tinting)

B. Backend Core (src/)

YOLO vehicle detection

YOLO plate detection

PaddleOCR plate reading

Automatic text correction (Indian plate rules)

Tracking (Kalman filter + IoU matching)

Utility functions (drawing, snapshots, QImage conversion)

Centralized configuration

Theme management and broadcasting

C. Storage Layer (SQLite + file system)

Asynchronous DB insertion (thread-safe, non-blocking)

Stores:

Full frame

Plate crop

Vehicle type

Track ID

Timestamp

OCR text

Automatic cleanup on delete

3. KEY MODULES AND THEIR RESPONSIBILITIES
3.1 run.py

Starts PyQt5 app

Applies theme

Opens MainWindow

3.2 app/main_window.py

Central home dashboard.

Features:

Start detection

Open snapshots

View history

Toggle theme

Auto icon recoloring

Prevent duplicate detection windows

Safe window creation and cleanup

3.3 app/detect_window.py
Contains two parts:

A. DetectionWorker (QThread)
B. DetectWindow (UI)

A. Background Detection Thread:

Opens IP camera (DroidCam)

Runs YOLO vehicle detection

Tracks vehicles (Kalman filter + IoU)

Runs YOLO plate detection within each vehicle crop

Lazy-loading PaddleOCR

Corrects OCR text

Limits OCR calls (anti-freeze strategy)

Avoids duplicate DB writes using:

Per-track cooldown

Last saved text caching

Saves both:

full frame

plate crop

B. UI:

Displays live feed

Shows FPS and vehicle count

Buttons: Start, Stop, Snapshot

Auto theme-aware buttons

Converts BGR → QImage → QLabel

Snapshot saving

Handles safe thread stop

3.4 app/history_window.py

Powerful searchable dashboard.

Features:

Plate & frame thumbnails

Auto-tinted icons

Search by text

Filter by date

Filter by vehicle type

Export CSV

Delete selected entries (DB + file deletion)

Double click → open full image

Custom styled table for light/dark theme

3.5 app/image_viewer.py

Standalone image viewer window:

Large display

Fit-to-window scaling

Responsive on resize

3.6 app/database.py
Major improvements in V5:

AsyncDBWriter thread → non-blocking writes

Save images atomically

Delete records + related files

Thread-safe connection

Timestamp with microsecond precision

This makes V5 lag-free, even when many plates are detected.

4. BACKEND CORE
4.1 src/config.py

Centralized configuration file.

Contains:

Base paths

YOLO model paths

Camera URL

FPS parameters

OCR settings

Preprocessing flags

Confidence thresholds

Allows project-wide tuning in a single location.

4.2 src.detector.py

This is the heart of the AI system.

Key responsibilities:

YOLOv8 vehicle detection

YOLOv8 plate detection

PaddleOCR lazy loading

OCR text extraction + correction

Plate text cleanup rules

State-code correction

Safe detection with auto-scaling

Indian license plate correction logic

V5 introduces:

Replace wrong characters (O→0, I→1, etc.)

Smart cleanup of noisy OCR output

Support for multiple OCR output formats

4.3 src.ocr_reader.py

Standalone OCR pipeline with:

Preprocessing

Contrast enhancement

Sharpening

Resize ×2

Adaptive thresholding (optional)

PaddleOCR wrapper

Text cleaning

Used as an alternative OCR path.

4.4 src.tracker.py

Vehicle tracking module.

Features:

IoU matching

Kalman filtering (8-state model)

Handle missing detection gracefully

Track ID management

Avoid repeated OCR (ocr_done flag)

Smooth bounding boxes

4.5 src.icon_loader.py

Theme-aware automatic icon tinting.

Auto-detect SVG/PNG

Tint pixels depending on theme

Ensures consistency with Material UI themes

4.6 src.theme_manager.py

Full theme management engine.

Two Material-style themes: LIGHT & DARK

Global stylesheet injection

Signal dispatcher to notify all windows

Helper functions for table and widget styling

4.7 src.utils.py

Utility functions:

Draw vehicle box

Draw plate box

Save snapshot

Convert BGR → QImage

5. DETECTION STORAGE
V5 structure:
detections/
   frames/
   plates/
snapshots/


Images stored with timestamp filenames:

frame_YYYYMMDD_HHMMSS_micro.jpg
plate_YYYYMMDD_HHMMSS_micro.jpg

6. PERFORMANCE IMPROVEMENTS IN V5
Compared to earlier versions, V5 introduces:
1. Async DB Writer

Zero UI freezing

Very fast high-FPS performance

2. Lazy OCR Loading

PaddleOCR loads only once

No startup lag

No GUI freeze

3. OCR Throttling

max_ocr_per_frame limit

Per-track cooldown

Prevents CPU overload

4. Tracking + Kalman Smoothing

Reduces jitter

Improves plate box stability

More reliable cropping

5. Confident OCR Filtering

Removes false positives

Only high-confidence values stored

6. Theme-aware icons

All icons automatically recolor based on theme

7. Clean modular architecture

Perfect folder separation

Easy debugging

Expandable

7. NEW MAJOR FEATURES IN V5
Feature	Description
PaddleOCR smart pipeline	Indian plate correction rules
Async DB Writer Thread	Ultra-fast performance
Kalman Filter Tracking	Smooth bounding boxes
Tinted SVG icons	Theme-aware dynamic icons
Smart cooldown-based OCR	Prevents database spam
More robust plate detection	Avoids small crops
Enhanced history window	Export + delete + thumbnails
Material UI theming	Professional look
Real-time FPS control	Stable FPS
Tree diagram generator	Auto project documentation
Full project code exporter	Collect all code into one file
Safer window recreation	No duplicate windows
FINAL COPY-PASTE SUMMARY (SHORT VERSION)

Version 5 is a fully modular, production-grade vehicle and license-plate detection system using YOLO, tracking, and OCR. It includes Kalman-based tracking, PaddleOCR text recognition, smart plate correction, async database writing for maximum performance, theme-aware vector icon rendering, and a complete historical dashboard with filtering, preview, export, and deletion. The codebase is fully reorganized into UI (app), backend (src), assets, detections, models, and snapshots, with a centralized global configuration system. V5 is significantly more stable, faster, and richer than all previous versions.
VERSION 7 — COMPLETE PROJECT SUMMARY (Standalone Overview)
Project: YOLO_Realtime — Ocean Drive / AutoVision Pro (v7)
Features: Real-Time Vehicle Detection, ANPR, OCR, History, Theme System, Settings, Splash Loader, Async DB System
1. PROJECT ARCHITECTURE (High-Level)

Version 7 has a clean, modular, production-style architecture:

ROOT
YOLO_Realtime/
│── run.py                     # Full application boot + splash + async warm-up
│── detections.db              # SQLite database
│── settings.json              # Persisted user settings
│── PROJECT_EXPORT.txt         # Auto-generated code + tree
│── requirements.txt
│── readme.txt

Application Modules
app/                           # All UI windows (PyQt5)
src/                           # Core engine modules (YOLO, OCR, theme, settings)
models/                        # YOLO vehicle + plate detectors
detections/                    # Saved frames + plate crops
snapshots/                     # Manual snapshots
assets/icons/                  # Theme-aware icons
assets/splash/                 # Retrowave splash animation
input_videos/                  # Optional test videos

2. RUNTIME BOOT-SEQUENCE (run.py)
Core Flow

Start Qt application

Apply theme from settings.json

Show animated splash (Retrowave GIF)

Initialize components step-by-step with progress:

Create YOLOWrapper

Start YOLO warm-up asynchronously

Initialize database + async writer thread

Load OCR configuration

Prepare UI system

Remove splash only when everything is ready

Launch MainWindow(detector, database)

App runs

This produces a non-blocking startup where the splash is interactive and does not freeze.

3. CORE SYSTEM COMPONENTS
3.1 YOLOWrapper (src/detector.py)

This module wraps:

YOLO vehicle detection

YOLO license-plate detection

EasyOCR text extraction

Indian-format plate validation + cleanup

Warm-up support

Key Capabilities

Loads two YOLO models:

vehicle_yolov8s_best_v1 / v2

license_plate_recognition_v1

Performs vehicle detection → returns:

{ xyxy, cls, conf }


Performs plate cropping inside each vehicle

Uses EasyOCR with auto lazy-loading

Cleans text:

Removes noise, whitespace, dashes

Uppercases

Removes invalid characters

Performs format validation via regex

Warm-up is executed in a background thread

This prevents lag on first frame.

3.2 OCR Engine (src/ocr_reader.py)

Separate alternative OCR engine using PaddleOCR.

Provides:

Aggressive preprocessing (resize, contrast, sharpen)

Dual-format safety parsing for OCR outputs

Confidence filtering

Automatic switching based on settings

3.3 Database Layer (app/database.py)

This is a full asynchronous write engine, optimized for real-time apps:

Components

AsyncDBWriter (Thread)

Runs independently

Receives insertion tasks via Queue

Saves full frame + plate crops

Inserts into DB

Non-blocking for main app

DatabaseHelper

Initializes DB tables:

users
plate_history


Handles:

User registration

User login verification

Async save of detection history

Cleanup (delete record + image files)

Fetch all history

DB Fields

id

track_id

plate_text

confidence

vehicle_class

timestamp

full_frame_path

plate_crop_path

4. USER INTERFACE LAYERS (app/)
4.1 Splash Screen — Animated (app/splash_screen.py)

Frameless

Retrowave GIF

Text: Ocean Drive + © 2025 Oscar

Progress bar with dynamic text

Auto close timeout

Programmatic closing when progress hits 100

4.2 MainWindow (app/main_window.py)

Acts as the Control Center, providing:

Main Buttons

Launch Analyzer (YOLO Live)

Open Media Vault (snapshots folder)

Analytics & Records (History)

Settings (theme / model paths / FPS / camera URL)

Features

Theme-aware SVG icons automatically tinted

Realtime icon reload on theme change

Model existence checks

Live window center alignment

Passes shared YOLO + DB objects into detection window

4.3 DetectWindow (app/detect_window.py)

This is the live detection monitor, named GalaxyVision — Live Monitor.

Features

Camera live feed using settings["camera_url"]

YOLO detection pipeline (vehicles + plates)

OCR stabilization using segment locking:

Splits into s1, s2, s3, s4

Confirms segments across multiple frames

Produces stable plate output

Auto-saving validated plates to DB

Watermark: "AutoVision Pro @Oscar"

Frame-by-frame FPS counter

Vehicle count display

Clock (System Time)

Snapshot saving to snapshots/

Auto camera reconnect logic

Clean stop on window close

Worker Thread — DetectionWorker

Runs detection in a QThread:

Reads frames

Handles camera reconnect attempts

Runs YOLO vehicle + plate detection

Runs OCR

Stabilizes result via repeated segments

Emits:

frame_ready

FPS

vehicle count

OCR text

status messages

4.4 HistoryWindow (app/history_window.py)

A full-featured analytics window.

Capabilities

Search by plate text

Filter by:

Date range

Vehicle type

Export filtered rows to CSV

Delete selected records (with associated files)

Clickable thumbnails:

Plate crop

Full frame

Double-click to view full frame

Auto theme reaction (registered to dispatcher)

Table resizes columns smartly

4.5 SettingsWindow (app/settings_window.py)

Edits the JSON settings file in a user-friendly UI.

Settings Managed

camera_url

theme (LIGHT/DARK)

FPS (1–60)

Vehicle model path (absolute/relative)

Plate model path (absolute/relative)

Built-in Mechanisms

Path validation

Absolute-to-relative conversion

Automatic persistence to settings.json

Restarts advised after saving

4.6 ImageViewer (app/image_viewer.py)

Simple standalone image viewer:

Fit mode

Resize-responsive

Close button

Designed for HistoryWindow.

5. THEME SYSTEM (src/theme_manager.py)

Version 7 includes a full Material UI theme engine with:

Modes

LIGHT

DARK

Key Elements

Central theme dispatcher signal

Global theme persistence to settings.json

Live broadcasting to all registered widgets

Icon tinting via theme-aware loaders

Separate style blocks for table, widgets, headers

6. CONFIGURATION (src/config.py)

Provides centralized access to all runtime parameters.

Includes

Base paths (BASE_DIR, MODELS_DIR, etc.)

YOLO model paths (resolved from settings.json)

Camera URL

YOLO detection configs (size, conf, IOU)

FPS management

OCR parameters

Snapshot folder creation

All parameters are pulled dynamically from settings.json.

7. UTILITY MODULES (src/utils.py, src/icon_loader.py, src/svg_icon.py)
utils.py

draw_vehicle_box

draw_plate_box

save_snapshot

bgr_to_qimage

icon_loader.py

Universal icon loader:

Auto-detect extension (svg/png/jpg/ico)

Auto tint based on theme

svg_icon.py

SVG vector tinting with anti-aliased rendering

8. MODELS AND DATA
models/

vehicle_yolov8s_best_v1.pt

vehicle_yolov8s_best_v2.pt

license_plate_recognition_v1.pt

detections/

frames/ → Full frames from async writer

plates/ → Plate crops

snapshots/

Manual snapshots via DetectWindow UI

9. LOGIC QUALITY & PERFORMANCE FEATURES (V7)

Version 7 includes multiple performance and stability enhancements:

Performance

Async YOLO warm-up

Async DB writer

QThread detection worker

Sleep-based frame pacing

High-FPS OCR stabilization

GPU detection when available

Reliability

Auto-reconnect camera logic

Fallback OCR parsing formats

Safe file saving

Model path validation

JSON corruption recovery

UX Enhancements

Live theme switching

Responsive splash

Watermark overlay

Clickable thumbnails

Efficient table resizing

Clock + status labels

10. EXECUTIVE SUMMARY (ONE-PARAGRAPH FORM)

Version 7 of YOLO_Realtime is a fully integrated, production-grade ANPR system with modular architecture, real-time YOLO detection, stabilized OCR, asynchronous database storage, themable UI, a dynamic splash-based startup loader, and robust configuration management. The system unifies high-performance detection threads, platform-aware UI components, and persistent user settings to form a complete, interactive desktop solution capable of live vehicle analysis, number plate extraction, record management, theme switching, and real-time video monitoring through network or USB cameras.
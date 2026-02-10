1. PROJECT DIRECTORY STRUCTURE (V6)
YOLO_Realtime
│
├── run.py                          # Main entry, starts splash → main window
├── PROJECT_EXPORT.txt              # Auto-generated project tree + code
├── ALL_CODE_COMBINED.txt           # Combined source file
├── Generate_structure.py           # Directory tree generator
├── collect_all_code.py             # Dumps all .py files into one text
├── detections.db                   # SQLite DB (users + plate history)
│
├── app/                            # Application UI windows
│   ├── main_window.py
│   ├── detect_window.py
│   ├── history_window.py
│   ├── image_viewer.py
│   ├── database.py
│   ├── splash_screen.py
│   ├── diagram.py
│   └── __init__.py
│
├── src/                            # Core logic (models, OCR, themes, utils)
│   ├── config.py
│   ├── detector.py
│   ├── ocr_reader.py
│   ├── theme_manager.py
│   ├── theme_styles.py
│   ├── utils.py
│   ├── icon_loader.py
│   ├── svg_icon.py
│   └── __init__.py
│
├── models/                         # YOLO models
│   ├── vehicle_yolov8s_best_v1.pt
│   ├── vehicle_yolov8s_best_v2.pt
│   └── license_plate_recognition_v1.pt
│
├── detections/
│   ├── frames                      # Fullframe images saved by DB writer
│   └── plates                      # Plate crops
│
├── snapshots/                      # Manual snapshots saved by UI
├── assets/icons                    # UI Icons (theme-aware SVGs)
├── assets/splash/retrowave.gif     # Splash screen animation
│
├── input_videos                    # Optional test videos
├── number_plate/ocr_samples        # OCR reference images
├── readme.txt
└── requirements.txt

2. APPLICATION WORKFLOW OVERVIEW
Startup Flow

run.py applies the Dark theme.

Shows Animated GIF splash screen (Retrowave style).

Loads Main Window after splash.

3. MAIN UI WINDOWS (app/)
3.1 splash_screen.py

Frameless animated splash screen.

Shows GIF + title + copyright.

Auto closes after specified duration.

3.2 main_window.py

Central dashboard with:

Buttons:

Start Detection → opens DetectWindow

Open Snapshots → opens folder

View Plate History → opens HistoryWindow

Toggle Theme → Light/Dark theme switching

Features:

Auto-updates icons depending on theme

Window centering

Smooth theme broadcast to child windows

3.3 detect_window.py (LIVE YOLO FEED)

A large, feature-rich window:

Highlights

Real-time YOLOv8 vehicle detection

Real-time YOLOv8 plate detection

OCR (EasyOCR / PaddleOCR depending on mode)

Plate text stabilization using segment locking technique

Watermarked preview: “AutoVision Pro @Oscar”

Live FPS counter

Vehicle count

Snapshot saving

Window centering

Theme-aware icons

Clock display

DetectionsWorker Thread

Runs independently:

Maintains stable FPS

Performs vehicle detection

Plate detection inside each vehicle

OCR with cleaning

Emits signals for:

New frame

Status

FPS

Vehicle count

OCR text

Avoids blocking UI using:

QThread

Sleep based on target FPS

Async DB saves

3.4 history_window.py

Sophisticated UI for viewing saved plate data.

Features:

Search by plate text

Filter by:

Date range

Vehicle type

CSV export

Delete selected records

Thumbnails for full frame and plate crop

Double-click to enlarge images

Theme-aware icons and styling

Auto-resized columns

Stores:

Plate image

Full frame

Plate text

Confidence

Vehicle type

Track ID

Timestamp

Record ID

3.5 image_viewer.py

Minimal window for viewing full-size images.

Supports resizing

Fit-to-window mode

3.6 database.py

Handles all database operations.

Key components:
Tables

users – login credentials

plate_history – detection results

Asynchronous DB writer

Uses a background thread (AsyncDBWriter)

Saves:

Full frame

Plate crop

Metadata

Prevents UI and detection lag

Functions

register_user

validate_user

save_plate_history (async)

get_history

delete_plate_history

close

4. CORE ENGINE (src/)
4.1 detector.py (YOLO Wrapper)

Controls detection pipeline.

Performs:

YOLO vehicle detection

YOLO plate detection

OCR using EasyOCR (raw grayscale)

Basic plate validation

Cleaning and formatting

Notes:

Warm-up inference for stable speed

Local crop inference

Filtering small crops

Plate box scaling

4.2 ocr_reader.py (PaddleOCR engine)

Optional OCR pipeline

Preprocessing (grayscale, resize, contrast, sharpen)

Confidence threshold filtering

Returns (text, confidence)

Provides an alternative OCR engine with higher accuracy.

4.3 config.py

Global config values:

Paths (BASE_DIR, models, snapshots etc.)

YOLO parameters (conf, IOU, limit)

FPS settings

OCR settings (min crop size, threshold)

Camera URL

Creates folders if missing

4.4 theme_manager.py

Full theme engine with:

Dark/Light themes

Material UI style

Theme signals

Auto-updating widgets

4.5 utils.py

Utility functions:

Draw vehicle box

Draw plate box

Save snapshot

Convert BGR → QImage

Clean YOLO-style overlay look.

4.6 icon_loader.py / svg_icon.py

Theme-aware icon tinting

Loads SVG + raster icons

Auto color based on theme (white/black)

5. YOLO Models (models/)

Three included models:

vehicle_yolov8s_best_v1.pt

vehicle_yolov8s_best_v2.pt

license_plate_recognition_v1.pt

Used by detector for detection.

6. DATA STORAGE
detections/

frames/ → full captured frames

plates/ → plate crops (saved by async writer)

snapshots/

Manual snapshots from preview window

detections.db

Stores:

User logins

Plate detection history

7. AUTOMATION FILES
Generate_structure.py

Generates directory tree

Saves to directory_structure.txt

generate_tree_and_collect_code.py

Generates project export

Collects all .py files into one large file

collect_all_code.py

Dumps every Python file inside ALL_CODE_COMBINED.txt

8. VERSION 6 – KEY FEATURES SUMMARY

Full desktop UI (PyQt5)

Animated splash screen

Real-time vehicle + plate detection

YOLOv8 inference engine

OCR with EasyOCR/PaddleOCR

Stable FPS threading

Async DB saving (no lag)

Detailed history window

Thumbnails + image viewer

Live watermark and clock

Light/Dark mode with icon tinting

Modular design (app/, src/)

Auto-clean snapshots

Export features (CSV, combined code, project tree)
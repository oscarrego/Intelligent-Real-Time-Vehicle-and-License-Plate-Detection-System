PROJECT SUMMARY – VERSION 4 (V4)
YOLO_Realtime – Vehicle Detection + License Plate Detection + OCR + History Dashboard

Version 4 is the largest and most advanced version of the YOLO detection system.
It introduces:

A modular architecture

Background-thread detection

OCR support (EasyOCR)

Plate history dashboard

Image viewer

Light/Dark themes

Centralized config

Organized detections directory (frames + plates)

CSV export

Deleting history records & image files

Multiple YOLO model versions

Full MVC-like separation

V4 is a production-quality architecture, well-organized, scalable, and UI rich.

1. PROJECT DIRECTORY STRUCTURE (V4)
YOLO_Realtime/
│
├── run.py                               # Application entry point
├── PROJECT_EXPORT.txt                    # Auto-generated combined export
├── readme.txt
├── requirements.txt
│
├── detections/                           # Automatically created detection history
│   ├── frames/                           # Full-frame saved detections
│   └── plates/                           # Plate-only crops
│
├── snapshots/                            # Manual snapshots (from UI)
│
├── models/                               # ML Models
│   ├── vehicle_yolov8s_best_v1.pt
│   ├── vehicle_yolov8s_best_v2.pt
│   └── license_plate_recognition_v1.pt
│
├── input_videos/                         # Optional videos
│
├── number_plate/
│   └── ocr_samples                       # Samples for OCR testing
│
├── app/                                  # UI Layer (PyQt Windows)
│   ├── login_window.py                   # Login page
│   ├── main_window.py                    # Main dashboard
│   ├── detect_window.py                  # Live detection window (Threaded)
│   ├── history_window.py                 # Plate detection history dashboard
│   ├── image_viewer.py                   # Full-screen image viewer
│   ├── database.py                       # SQLite DB helper
│   └── __init__.py
│
├── src/                                  # Backend core (Models, OCR, Utils, Config)
│   ├── config.py                         # Global configuration
│   ├── detector.py                       # YOLO + OCR wrapper
│   ├── ocr_reader.py                     # EasyOCR pipeline + preprocessing
│   ├── theme_manager.py                  # Light/Dark theme manager
│   ├── utils.py                          # Drawing functions, snapshot helpers
│   └── __pycache__/
│
└── generate_tree_and_collect_code.py     # Script to produce PROJECT_EXPORT.txt

2. SYSTEM OVERVIEW

V4 consists of 3 layers:

A. UI Layer (app/)

PyQt5 windows

User interaction

Table dashboards

Buttons, forms, image previews

Theme switching

B. Detection Layer (src/detector.py + OCR)

YOLO model wrapper

Vehicle detection

Plate detection

OCR preprocessing

OCR reading (EasyOCR)

Confidence thresholding

C. Storage Layer (app/database.py)

SQLite database

User accounts

Plate detection history

Full-frame + plate image storing

Delete support (removes files + DB entry)

3. PYTHON MODULES BREAKDOWN (DETAILED)
3.1 run.py

Launches application

Applies default theme (DARK)

Opens Login Window

Simple and clean.

3.2 app/login_window.py

Provides:

Features:

Username + Password login

Registration

Validation against SQLite DB

On success → opens MainWindow

Basic UI layout

No theming logic here (handled by theme_manager globally).

3.3 app/main_window.py

The dashboard after login.

Provides 6 major buttons:
Feature	Description
Start Detection	Opens DetectWindow (live YOLO detection)
Open Snapshots	Opens manual snapshot folder
View Users	Reads DB → Popup table
View Plate History	Opens HistoryWindow
Theme Toggle	Switch between DARK/LIGHT
Logout	Ends session
Key Improvements in V4:

Dedicated history window (V3 did not have it)

Theme switching using theme_manager

Clean and simple UI layout

3.4 app.detect_window.py

This is the live detection UI.

Major new design:

Detection runs inside a QThread (DetectionWorker), ensuring:

UI never freezes

Higher FPS

Smooth rendering

Responsibilities:
DetectionWorker thread

Opens camera

Runs YOLO vehicle detection

Runs YOLO plate detection inside each vehicle crop

Performs OCR on plate crop

Saves new plate results to DB

Saves full frame + crop automatically with timestamps

Emits signals:

frame_ready

fps

vehicle count

status

OCR text

DetectWindow UI

Displays live video feed

Shows FPS & vehicle count

Shows live OCR results

Buttons: Start, Stop, Save Snapshot

Uses src.utils conversions from BGR → QImage

This is far more advanced than V3’s realtime_detect.py.

3.5 app.history_window.py

A full history dashboard.

Features:

Thumbnail table view

Plate crop (clickable)

Full frame (clickable)

Plate text

Vehicle type

Confidence

Timestamp

Search filters

Plate text

Date range

Vehicle type dropdown

Export to CSV

Delete history records

Removes DB entry

Deletes corresponding image files

Double-click to view full frame

This window turns V4 into a complete forensic logging system.

3.6 app.image_viewer.py

Simple window for displaying a large image.

Supports resizing

Fit-to-window mode

Close button

Used by history_window.

3.7 app.database.py

SQLite storage system.

Tables:
users

id

username

password

plate_history

id

plate_text

confidence

vehicle_class

timestamp

full_frame_path

plate_crop_path

Directory management:
detections/frames/
detections/plates/

Functions:

register_user

validate_user

save_plate_history (writes images + DB entry)

get_history

delete_plate_history

4. BACKEND MODULES (src/)
4.1 src/config.py

Central configuration file.

Contains:

Base paths

Model paths

YOLO inference settings

Camera URL

Target FPS

OCR settings (languages, thresholds, preprocessing flags)

Makes the entire project parameterized and adjustable in one place.

4.2 src.detector.py — Core detection engine

YOLOWrapper supports:

Vehicle detection

Resizing to inference size

Scaling boxes back to real-frame coordinates

Plate detection inside vehicles

Detects plate locations

Crops plate regions

Preprocesses for OCR

OCR (EasyOCR)

Preprocessing:

grayscale

sharpen

CLAHE

resize ×2

Cleans extracted text

Filters based on confidence

Returns (plate_text, confidence)

This file is the heart of the entire system.

4.3 src.ocr_reader.py

An alternative, modular OCR engine separate from YOLOWrapper.

Provides:

preprocess_plate()

clean_plate_text()

read_plate()

Designed for reuse and external adjustments.

4.4 src.theme_manager.py

Handles theme switching.

Themes:

DARK

LIGHT

Function:

apply_theme(app, theme)

Maintains the global theme state.

4.5 src.utils.py

Utility functions:

draw_vehicle_box()

draw_plate_box()

save_snapshot()

bgr_to_qimage()

Used by detect_window and backend.

5. MODELS DIRECTORY
Contains:

Two versions of YOLOv8 vehicle model

One license plate detection model

V4 can easily switch or upgrade to new models.

6. DETECTIONS DIRECTORY

Automatically organized into:

frames/ — full annotated detections

plates/ — cropped plate regions

Files are auto-named by timestamp.

7. SNAPSHOTS DIRECTORY

Stores manual snapshots from UI.

8. NEW OR MAJOR FEATURES OF V4
Feature	Description
Threaded Detection	Non-blocking, smooth FPS
Central Config	All system settings in one file
OCR Preprocessing	Sharpen, contrast, resize, grayscale
OCR Confidence Filtering	Prevents false positives
Plate History Dashboard	Filter, search, delete, export
Image Viewer	Zoomed view for frames/plates
Light/Dark Theme Switching	Professional UI
Better Detection Abstraction	src.detector.py clean design
Organized File Storage	frames/ + plates/
Signal-based UI Updates	Smooth PyQt video feed
Database-Linked Image Cleanup	Deletes both DB + image files
YOLO Model Modular Loading	Easily replace models
FINAL SUMMARY (COPY-PASTE READY)

Version 4 delivers a complete, modular, production-level YOLO vehicle and license-plate detection system. It includes threaded real-time detection, OCR text recognition with advanced preprocessing, a full detection history dashboard with filtering and CSV export, a centralized configuration system, theme switching, improved UI organization, and structured file storage for frames, plates, and snapshots. The architecture is divided into UI (app), backend/core (src), and storage logic (database + file system), making the project scalable, maintainable, and feature rich.
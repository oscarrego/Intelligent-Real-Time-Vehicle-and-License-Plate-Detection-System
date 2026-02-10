VERSION v1 — PROJECT SUMMARY
1. Project Structure Overview

Your v1 project contains the following major components:

Documentation

Synopsis, diagram, and first-page files for academic submission.

Dataset

VehicleDataset with train and test folders (intentionally skipped in export).

Core Code

main.py — The complete Real-Time Detection UI using PyQt5.

database.py — SQLite-based screenshot & detection log manager.

generate_tree_and_collect_code.py — Utility tool to generate report/export.

Resources

vehicle_model.h5, vehicle_model.keras — ML model files.

vehicle_detection.db — SQLite database.

captures/ — folder storing screenshot images.

screenshots/ — static screenshots for documentation.

__pycache__ — Python cache.

2. Functionality Summary (v1)
A. Real-Time Detection

Your GUI app (main.py):

Opens a DroidCam RTSP stream using OpenCV.

Loads a Keras model (vehicle_model.keras).

Supports vehicle classes: airplane, boat, car, motorcycle, truck.

Performs:

Prediction every frame

Confidence measurement

Label overlay

Progress bar update

Live preview scaling (16:9 forced)

Controls

Pause/Resume detection

Manual screenshot capture

Exit button

Tabs

Live Preview – the video stream + detection overlay.

Captured Screenshots – a table showing saved captures.

3. Database Structure (v1)
Tables Created Automatically:

detection_log

Stores temporary predictions (not shown in UI).

captured_screenshots

Stores screenshot class, confidence, path, timestamp.

Database operations:

save_capture()

save_log()

get_captures()

get_logs()

4. Utilities (v1)
generate_tree_and_collect_code.py

Creates a directory tree representation.

Exports all .py files into a single PROJECT_EXPORT.txt.

Skips dataset folders (train, test).

Useful for submission and documentation.

5. Technical Limitations / Issues (v1)

(These will help compare with v2/v3 when you upload them.)

Hard-coded DroidCam URL

"http://192.168.29.184:4747/video"

Breaks if network/device changes.

Fixed 900x500 video container

Not responsive, not DPI-aware.

Prediction threshold is fixed (0.5)

Cannot modify from UI.

Database logging insufficiently integrated

detection_log is created but not shown anywhere.

UI is monolithic

All logic in one big file (main.py).

No modular window separation (settings/history/etc.).

No exception handling

If model file or camera fails, program exits abruptly.

Model loaded from Keras file without versioning

No fallback model, no version check.

Screenshot capture path is fixed

Always stored in /captures/ with no option to customize.

No threading

GUI may freeze if camera stream lags.

No icon, splash screen, or branding

Visual identity is basic.

6. Possible Upgrade Areas (to check in next versions)

When you send v2 or other versions, I will compare them, but here are the natural upgrade areas from v1:

UI/UX

Add separate modules: detect_window.py, history_window.py, settings_window.py.

Add navigation menu instead of tabs.

Modern styling and animations.

Camera Handling

Add camera selector.

Add proper reconnect mechanism.

Support USB webcam fallback.

Model Handling

Allow selecting different models from UI.

Display model version and metadata.

Database

Add image preview inside logs.

Add search/filter.

Add delete function.

Architecture

Use MVC-like structure.

Split code into multiple modules for maintainability.

Performance

Use threading/qasync to prevent UI freezing.

Pre-load model asynchronously.
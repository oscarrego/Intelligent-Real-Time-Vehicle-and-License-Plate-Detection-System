1. PROJECT DIRECTORY STRUCTURE (V3)
YOLO_Realtime
│
├── PROJECT_EXPORT.txt               # Combined project export (auto-generated)
├── run.py                           # Application entry point (opens login window)
├── t.py                             # Test script for loading YOLO plate model
├── detections.db                    # SQLite database for users + snapshots
├── requirements.txt                 # Python dependencies
│
├── app/                             # Main application logic
│   ├── login_window.py              # Login + registration UI
│   ├── main_window.py               # Main dashboard after login
│   ├── realtime_detect.py           # YOLO detection window (vehicles + plates)
│   ├── database.py                  # SQLite helper functions
│   ├── utils.py                     # Empty placeholder for utilities
│   └── __init__.py
│
├── models/
│   ├── best.pt                      # YOLOv8 vehicle detection model
│   └── lpr.pt                       # License plate detection model
│
├── number_plate/
│   └── images                       # Folder for storing plate crops (empty)
│
├── detections/                      # Folder (empty) meant for detection data
├── snapshots/                       # Saved snapshots from detection window
├── input_videos/                    # Placeholder for video files
│
└── generate_tree_and_collect_code.py
                                      # Script to export folder tree + Python source

2. PYTHON CODE SUMMARY (FILE-BY-FILE)
2.1 run.py

Minimal launcher file.

Imports LoginWindow.

Creates QApplication and opens login UI.

2.2 t.py (Test Script)
model = YOLO("E:/Project/Code_and_Files/YOLO_Realtime/models/license_plate.pt")


Simple standalone tester to confirm the license plate model loads correctly.

2.3 generate_tree_and_collect_code.py

Purpose:

Generate a directory tree.

Combine all .py files into one PROJECT_EXPORT.txt.

Key features:

Recursively walks folders

Writes directory tree section

Writes all Python source code

Saves everything into a single export file

This file does NOT skip dataset folders in V3 (unlike V2).

3. app/ MODULE DETAILS
3.1 app/database.py

SQLite database handler providing:

Tables created:

users

id (PK)

username (unique)

password (plaintext)

snapshots

id

vehicle_name

image_path

timestamp

Functions:

register_user(username, password)

validate_user(username, password)

save_snapshot(vehicle_name, image_path)

close()

Database file stored as:
detections.db

3.2 app/login_window.py

Implements login + registration UI.

Key features:

Medium-sized centered window

Dark mode UI stylesheet

Username & password inputs

Login + Register buttons

Validation + message boxes

Opens MainWindow on successful login

3.3 app/main_window.py

Dashboard page after login.

Provides 4 main controls:

Start Detection
Launches realtime_detect.py in a separate process.

Open Snapshots
Opens the snapshots directory.

View Users
Opens popup table displaying all registered usernames.

Logout
Closes window and ends session.

UI Features:

Dark mode

Bigger buttons (50px height)

Center layout with padding

User-friendly popup designs

3.4 app.realtime_detect.py

This is the core detection engine.

Core Abilities

YOLOv8 vehicle detection (best.pt)

YOLOv8 license plate detection (lpr.pt)

Frame-by-frame optimized inference

FPS calculation

Vehicle count display

Plate crop preview overlay

Snapshot saving

Fullscreen/drag window support

Fully custom frameless UI with shadow

Processing Logic

Capture frame from DroidCam IP stream.

Resize to 640×640 for inference.

Run vehicle detection.

For each vehicle detect plate inside vehicle crop.

Draw:

Green corner boxes for vehicles

Yellow boxes for plates

Plate preview crop overlay

FPS & vehicle count

Convert BGR → RGB → QImage and render to UI.

Performance System

Uses torch.cuda if available

Runs detection every timer_interval_ms (≈12 FPS)

Prevents UI freezing

Ensures real-time output

3.5 app/utils.py

Empty placeholder file.
Included for future utility functions.

4. MODELS
Two YOLO models are bundled:

best.pt - Vehicle detection

lpr.pt - License plate detection

Both are used in real-time inside realtime_detect.py.

5. DATABASE FILE

detections.db contains:

users table

snapshots table

User credentials + snapshot metadata are stored here.

6. OTHER DIRECTORIES
number_plate/images

Intended to store recognized plate data (currently empty).

snapshots/

Stores images saved via Save Snapshot button.

detections/

Empty placeholder, possibly for future enhancements.

7. OVERALL FUNCTIONALITY SUMMARY

V3 is a fully working desktop application capable of:

User authentication

Real-time vehicle detection

Real-time license plate detection

Saving annotated snapshots

Displaying registered users

Running smoothly at stable FPS

Auto-exporting full project report

The system is modular, UI-polished, and models run efficiently.
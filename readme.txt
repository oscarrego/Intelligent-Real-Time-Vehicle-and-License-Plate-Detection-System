VERSION v2 — FULL TECHNICAL SUMMARY
1. Project Structure (v2)

Root:
E:\Project_30_10_2025(v2)\Code_and_Files\YOLO_Realtime

Key Folders and Files

app/

database.py — New DB system with users + snapshots

login_window.py — New login UI

main_window.py — Main dashboard UI

realtime_detect.py — YOLOv8 detection window

utils.py — Corrupted/empty (RTF header only)

__init__.py

__pycache__/

models/best.pt — YOLOv8 trained model

detections.db — SQLite DB for user accounts + snapshots

detections/ — Empty folder (intended for future?)

snapshots/ — Folder for saved detection images

input_videos/ — For testing video input

run.py — Application entry point

generate_tree_and_collect_code.py — Same style as v1

requirements.txt — Python dependencies

PROJECT_EXPORT.txt — Auto-generated combined file

2. Functional Overview (v2)

v2 moves from a single-file PyQt5 application (v1) to a multi-window, multi-module system with authentication and YOLOv8.

Major upgrades compared to v1:

Login + Registration system

Dashboard Main Window

YOLOv8 model (Ultralytics)

Frameless, animated detection window

Snapshot saving system

User table viewer

DB redesigned completely

3. Source Code Breakdown (v2)
A. run.py (Application Entry Point)

Simply loads LoginWindow and runs QApplication.

Main control flow:
LoginWindow → MainWindow → YOLO Detection Window.

B. app/database.py — Database Layer (NEW SYSTEM)
Location:

detections.db stored one level above /app.

Tables Created

users

id (PK)

username (unique)

password

snapshots

id

vehicle_name

image_path

timestamp (auto)

Features

User registration

User validation

Snapshot saving

Backward compatible alias add_user()

Opens DB on init

close() method provided

This is a major redesign — replaces v1’s detection_log + captured_screenshots.

C. app/login_window.py — Authentication UI
Window Features

Username, Password fields

Login button

Register button

Dark mode UI

Message boxes for feedback

Functionality

login_user() validates via database

On success → launches MainWindow(username)

register_user() adds a new account

Password stored in plaintext (security issue but typical for student project)

This is new functionality not present in v1.

D. app/main_window.py — Dashboard Window
Buttons:

Start Detection

Open Snapshots Folder

View Users (New feature)

Logout

Features

Launches YOLO detection in new subprocess

Uses Python:
subprocess.Popen([sys.executable, detect_script])

Opens snapshot directory using os.startfile()

View all users:

Reads from detections.db

Opens a QDialog with a QTableWidget

Fully styled dark theme

Security

Usernames are visible to all logged-in users (no restrictions)

E. app/realtime_detect.py — YOLOv8 Detection Window
New Major Component — Replaces v1 main.py
Key Features

Uses Ultralytics YOLOv8 (best.pt) for detection

Frameless window

Window drag support

Fullscreen toggle

Drop shadow effects

Animations (start button bounce)

Camera Feed

Hardcoded URL again:
"http://xxx.xxx.xx.xxx:xxxx/video"

Detection Loop

Timer-based frame updates (QTimer)

YOLO inference each frame

FPS calculation

Vehicle count using bounding boxes

Annotated frame drawn with YOLO’s .plot()

Controls

Start Detection

Stop

Save Snapshot

Status labels

FPS counter

Vehicle count

Snapshot Saving

Saves snapshot_YYYYMMDD_HHMMSS.jpg into /snapshots/

Does NOT save snapshot to database (only saved to filesystem)

Other UI Enhancements

Custom title bar buttons

Shadow around window

Smooth animations

Dark theme styling

F. app/utils.py

Contains only:
{ \rtf1 }

Appears corrupted or incomplete (should be removed or fixed).

G. generate_tree_and_collect_code.py (same as v1)

Creates directory tree

Exports all .py sources

Skips "train" and "test" folders

Slight path change for new project root

No functional changes.

4. Database File (detections.db)

Totally different from v1:

New user management system

New snapshot system

Old v1 tables (detection_log, captured_screenshots) no longer exist.

5. YOLO Model

v1 used TensorFlow Keras .keras

v2 uses Ultralytics YOLOv8 .pt model

Faster

More modern

Supports real-time annotation

Major architectural upgrade.

6. Snapshot System
v1:

Saved image + DB record

Log tab showed captures

v2:

Saves image to /snapshots/

Does NOT store data in UI

Uses a simple filesystem approach

Only the main window can open the folder

7. UI Architecture
v1:

Everything inside one file, main.py

Basic PyQt5 tabs

v2:

Login Window

Main Dashboard

Detection Window

All separated in modules

Clean, multi-window UX

Dark mode themes everywhere

Frameless custom title bar in detection window

Much more professional UI.

8. Requirements

requirements.txt added

Likely includes: PyQt5, ultralytics, opencv-python, etc.

(Not shown, but file exists.)

9. Issues / Weaknesses Noted in v2

(All details included.)

utils.py is corrupted (RTF string)

Password stored in plain text

YOLO model path is absolute, not relative

Camera URL hardcoded

Snapshots are not written to database

Users list visible to all users

No profile-level permissions

No detection history viewer (unlike v1)

No way to change camera source in UI

realtime_detect.py runs in a separate process, no IPC

10. Summary Sentence (One-Line Overview)

v2 transforms v1’s single-file TensorFlow GUI into a modular multi-window YOLOv8-based application with authentication, a dashboard, a custom frameless detection UI, a redesigned SQLite schema, and improved UI styling, while also introducing new snapshot handling, user management, and separation of components.
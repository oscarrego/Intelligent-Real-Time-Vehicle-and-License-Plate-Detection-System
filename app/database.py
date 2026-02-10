# app/database.py

import sqlite3
from pathlib import Path
import cv2
import threading
import queue
import time
from datetime import datetime
from src.config import BASE_DIR

DB_PATH = BASE_DIR / "detections.db"

# Directories for saving images
DETECTIONS_DIR = BASE_DIR / "detections"
FRAME_DIR = DETECTIONS_DIR / "frames"
PLATE_DIR = DETECTIONS_DIR / "plates"

FRAME_DIR.mkdir(parents=True, exist_ok=True)
PLATE_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# ASYNC DB WRITER (QUEUE BASED)
# ============================================================

class AsyncDBWriter(threading.Thread):

    def __init__(self, db_path):
        super().__init__(daemon=True)
        self.db_path = db_path
        self.queue = queue.Queue()
        self.running = True

        # independent connection in this thread
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()

    def run(self):
        while self.running:
            try:
                task = self.queue.get(timeout=0.5)
            except queue.Empty:
                continue

            if task is None:
                break   # shutdown

            self._process_task(task)

        self.conn.commit()
        self.conn.close()

    # ----------------------------------------------------
    def _process_task(self, task):
        """Execute DB insert in this async thread."""
        try:
            (
                track_id,
                plate_text,
                confidence,
                vehicle_class,
                timestamp,
                frame_path,
                plate_path
            ) = task

            self.cursor.execute(
                """
                INSERT INTO plate_history
                (track_id, plate_text, confidence, vehicle_class, timestamp, full_frame_path, plate_crop_path)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (track_id, plate_text, confidence, vehicle_class, timestamp, frame_path, plate_path)
            )

            self.conn.commit()

        except Exception as e:
            print("DB write error:", e)

    # ----------------------------------------------------
    def submit(self, task_tuple):
        """Add a task to queue."""
        self.queue.put(task_tuple)

    # ----------------------------------------------------
    def stop(self):
        self.running = False
        self.queue.put(None)   # unblock queue
        self.join(timeout=2.0)



# ============================================================
# DATABASE HELPER (MAIN CLASS)
# ============================================================

class DatabaseHelper:

    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.create_tables()

        # Create async writer thread
        self.writer = AsyncDBWriter(DB_PATH)
        self.writer.start()

    # ------------------------------------------------------------
    def create_tables(self):

        q1 = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
        """

        q2 = """
        CREATE TABLE IF NOT EXISTS plate_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            track_id INTEGER,
            plate_text TEXT,
            confidence REAL,
            vehicle_class INTEGER,
            timestamp TEXT,
            full_frame_path TEXT,
            plate_crop_path TEXT
        )
        """

        cur = self.conn.cursor()
        cur.execute(q1)
        cur.execute(q2)
        self.conn.commit()

    # ------------------------------------------------------------
    def register_user(self, username, password):
        try:
            cur = self.conn.cursor()
            cur.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    # ------------------------------------------------------------
    def validate_user(self, username, password):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password)
        )
        data = cur.fetchone()
        return data is not None

    # ------------------------------------------------------------
    # SAVE WITH ASYNC QUEUE (NON-BLOCKING)
    # ------------------------------------------------------------
    def save_plate_history(self, track_id, plate_text, confidence, vehicle_class, frame, plate_crop):

        # higher precision for multiple entries
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        frame_file = FRAME_DIR / f"frame_{timestamp}.jpg"
        plate_file = PLATE_DIR / f"plate_{timestamp}.jpg"

        # atomic image save
        try:
            cv2.imwrite(str(frame_file), frame)
            cv2.imwrite(str(plate_file), plate_crop)
        except Exception as e:
            print("Image save error:", e)

        # send write task to background writer
        self.writer.submit((
            int(track_id),
            plate_text,
            float(confidence),
            int(vehicle_class),
            timestamp,
            str(frame_file),
            str(plate_file)
        ))

    # ------------------------------------------------------------
    def get_history(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, track_id, plate_text, confidence, vehicle_class, timestamp, full_frame_path, plate_crop_path "
            "FROM plate_history ORDER BY id DESC"
        )
        return cur.fetchall()

    # ------------------------------------------------------------
    def delete_plate_history(self, record_id: int):
        """Delete DB record + associated images."""
        try:
            cur = self.conn.cursor()

            cur.execute(
                "SELECT full_frame_path, plate_crop_path FROM plate_history WHERE id = ?",
                (record_id,)
            )
            row = cur.fetchone()

            if row:
                full_frame, plate_crop = row

                cur.execute("DELETE FROM plate_history WHERE id = ?", (record_id,))
                self.conn.commit()

                try:
                    if full_frame and Path(full_frame).exists():
                        Path(full_frame).unlink()
                except:
                    pass

                try:
                    if plate_crop and Path(plate_crop).exists():
                        Path(plate_crop).unlink()
                except:
                    pass

                return True

            return False
        except Exception:
            return False

    # ------------------------------------------------------------
    def close(self):
        try:
            self.writer.stop()
        except:
            pass

        self.conn.close()

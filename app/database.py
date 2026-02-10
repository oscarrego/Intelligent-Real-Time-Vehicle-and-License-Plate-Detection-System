# app/database.py

import sqlite3
from pathlib import Path
import cv2
from datetime import datetime
from src.config import BASE_DIR

DB_PATH = BASE_DIR / "detections.db"

# Directories for saving images
DETECTIONS_DIR = BASE_DIR / "detections"
FRAME_DIR = DETECTIONS_DIR / "frames"
PLATE_DIR = DETECTIONS_DIR / "plates"

FRAME_DIR.mkdir(parents=True, exist_ok=True)
PLATE_DIR.mkdir(parents=True, exist_ok=True)


class DatabaseHelper:

    def __init__(self):
        # allow multiple threads to open DB independently
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.create_tables()

    # ------------------------------------------------------------
    # CREATE ALL TABLES
    # ------------------------------------------------------------
    def create_tables(self):

        # users table
        q1 = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
        """
        # plate detection history table
        q2 = """
        CREATE TABLE IF NOT EXISTS plate_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    # USER REGISTER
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
            return False  # username already exists

    # ------------------------------------------------------------
    # USER LOGIN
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
    # SAVE PLATE DETECTION HISTORY
    # ------------------------------------------------------------
    def save_plate_history(self, plate_text, confidence, vehicle_class, frame, plate_crop):

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        frame_file = FRAME_DIR / f"frame_{timestamp}.jpg"
        plate_file = PLATE_DIR / f"plate_{timestamp}.jpg"

        # save images
        cv2.imwrite(str(frame_file), frame)
        cv2.imwrite(str(plate_file), plate_crop)

        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO plate_history
            (plate_text, confidence, vehicle_class, timestamp, full_frame_path, plate_crop_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                plate_text,
                float(confidence),
                int(vehicle_class),
                timestamp,
                str(frame_file),
                str(plate_file)
            )
        )
        self.conn.commit()

    # ------------------------------------------------------------
    def get_history(self):
        cur = self.conn.cursor()
        cur.execute(
            "SELECT id, plate_text, confidence, vehicle_class, timestamp, full_frame_path, plate_crop_path FROM plate_history ORDER BY id DESC"
        )
        return cur.fetchall()

    # ------------------------------------------------------------
    def delete_plate_history(self, record_id: int):
        """Delete a plate_history record and remove image files if present."""
        try:
            cur = self.conn.cursor()
            # fetch file paths so we can delete images
            cur.execute("SELECT full_frame_path, plate_crop_path FROM plate_history WHERE id = ?", (record_id,))
            row = cur.fetchone()
            if row:
                full_frame, plate_crop = row
                # delete DB record
                cur.execute("DELETE FROM plate_history WHERE id = ?", (record_id,))
                self.conn.commit()
                # remove files if they exist
                try:
                    if full_frame and Path(full_frame).exists():
                        Path(full_frame).unlink()
                except Exception:
                    pass
                try:
                    if plate_crop and Path(plate_crop).exists():
                        Path(plate_crop).unlink()
                except Exception:
                    pass
                return True
            return False
        except Exception:
            return False

    # ------------------------------------------------------------
    def close(self):
        self.conn.close()

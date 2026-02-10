# database.py
import sqlite3
from datetime import datetime

DB_FILE = "vehicle_detection.db"

# Initialize tables
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Table for temporary logs (optional, used for debugging)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS detection_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        detected_class TEXT,
        confidence REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Table for manual screenshot captures
    cur.execute("""
    CREATE TABLE IF NOT EXISTS captured_screenshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        detected_class TEXT,
        confidence REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        image_path TEXT,
        notes TEXT
    )
    """)

    conn.commit()
    conn.close()

# Save a manual screenshot capture
def save_capture(detected_class, confidence, image_path, notes=""):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO captured_screenshots (detected_class, confidence, timestamp, image_path, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (detected_class, float(confidence), datetime.now(), image_path, notes))
    conn.commit()
    conn.close()

# Get all saved screenshot captures
def get_captures():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM captured_screenshots ORDER BY id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

# Save a temporary detection log (optional)
def save_log(detected_class, confidence):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO detection_log (detected_class, confidence, timestamp)
        VALUES (?, ?, ?)
    """, (detected_class, float(confidence), datetime.now()))
    conn.commit()
    conn.close()

# Get all detection logs
def get_logs():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM detection_log ORDER BY id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

# Initialize DB when imported
init_db()

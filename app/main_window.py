# app/main_window.py

import sys
import os
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget,
    QMessageBox, QTableWidget, QTableWidgetItem, QDialog, QHeaderView
)
from PyQt5.QtCore import Qt
from app.database import DatabaseHelper
from app.detect_window import DetectWindow
from app.history_window import HistoryWindow   # NEW IMPORT

from src import theme_manager
from src.config import BASE_DIR


class MainWindow(QMainWindow):
    def __init__(self, username):
        super().__init__()
        self.username = username
        self.db = DatabaseHelper()
        self.setWindowTitle(f"Vehicle Detection - Logged in as {username}")

        self.setGeometry(400, 200, 600, 480)

        self.detect_window = None
        self.history_window = None
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()

        self.start_btn = QPushButton("🚗 Start Detection")
        self.snapshot_btn = QPushButton("📸 Open Snapshots")
        self.view_users_btn = QPushButton("👥 View Users")

        self.history_btn = QPushButton("📄 View Plate History")   # NEW BUTTON

        self.theme_btn = QPushButton("🌞 Light Mode")
        self.logout_btn = QPushButton("🔒 Logout")

        # Button actions
        self.start_btn.clicked.connect(self.open_detection_window)
        self.snapshot_btn.clicked.connect(self.open_snapshots)
        self.view_users_btn.clicked.connect(self.view_users)
        self.history_btn.clicked.connect(self.open_history)   # NEW
        self.theme_btn.clicked.connect(self.toggle_theme)
        self.logout_btn.clicked.connect(self.logout)

        # Layout
        for btn in [
            self.start_btn,
            self.snapshot_btn,
            self.view_users_btn,
            self.history_btn,       # NEW
            self.theme_btn,
            self.logout_btn
        ]:
            btn.setMinimumHeight(50)
            btn.setCursor(Qt.PointingHandCursor)
            layout.addWidget(btn)

        layout.setContentsMargins(70, 40, 70, 40)
        layout.setSpacing(20)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def toggle_theme(self):
        app = QApplication.instance()

        if theme_manager.current_theme == "DARK":
            theme_manager.apply_theme(app, "LIGHT")
            self.theme_btn.setText("🌙 Dark Mode")
        else:
            theme_manager.apply_theme(app, "DARK")
            self.theme_btn.setText("🌞 Light Mode")

    def open_detection_window(self):
        if self.detect_window is None:
            self.detect_window = DetectWindow()
        self.detect_window.show()
        self.detect_window.raise_()
        self.detect_window.activateWindow()

    def open_history(self):
        """Open the Plate Detection History UI."""
        self.history_window = HistoryWindow()
        self.history_window.show()

    def open_snapshots(self):
        snapshot_dir = BASE_DIR / "snapshots"
        if not snapshot_dir.exists():
            QMessageBox.warning(self, "Not Found", "Snapshots folder not found!")
            return
        try:
            os.startfile(str(snapshot_dir))
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open folder:\n{e}")

    def view_users(self):
        db_path = BASE_DIR / "detections.db"
        if not db_path.exists():
            QMessageBox.warning(self, "Database Missing", "detections.db not found!")
            return

        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()
        try:
            cur.execute("SELECT username FROM users")
            users = cur.fetchall()
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to fetch users:\n{e}")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Registered Users")
        dialog.setGeometry(450, 300, 400, 300)

        table = QTableWidget()
        table.setColumnCount(1)
        table.setHorizontalHeaderLabels(["Username"])
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)

        table.setRowCount(len(users))
        for i, user in enumerate(users):
            item = QTableWidgetItem(user[0])
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            table.setItem(i, 0, item)

        layout = QVBoxLayout()
        layout.addWidget(table)
        dialog.setLayout(layout)
        dialog.exec_()

    def logout(self):
        self.close()
        QMessageBox.information(self, "Logout", "You have been logged out.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    theme_manager.apply_theme(app, "DARK")
    window = MainWindow("TestUser")
    window.show()
    sys.exit(app.exec_())

import sys
import subprocess
import os
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget,
    QMessageBox, QTableWidget, QTableWidgetItem, QDialog, QHeaderView
)
from PyQt5.QtCore import Qt
from app.database import DatabaseHelper


class MainWindow(QMainWindow):
    def __init__(self, username):
        super().__init__()
        self.username = username
        self.db = DatabaseHelper()
        self.setWindowTitle(f"Vehicle Detection - Logged in as {username}")

        # 🔹 Medium-size main window for better visibility
        self.setGeometry(400, 200, 600, 420)

        self.setStyleSheet(self.dark_mode_style())
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()

        # 🔹 Buttons
        self.start_btn = QPushButton("🚗 Start Detection")
        self.snapshot_btn = QPushButton("📸 Open Snapshots")
        self.view_users_btn = QPushButton("👥 View Users")
        self.logout_btn = QPushButton("🔒 Logout")

        # Connect actions
        self.start_btn.clicked.connect(self.start_detection)
        self.snapshot_btn.clicked.connect(self.open_snapshots)
        self.view_users_btn.clicked.connect(self.view_users)
        self.logout_btn.clicked.connect(self.logout)

        # 🔹 Set consistent button sizing and layout
        for btn in [self.start_btn, self.snapshot_btn, self.view_users_btn, self.logout_btn]:
            btn.setMinimumHeight(50)
            btn.setCursor(Qt.PointingHandCursor)
            layout.addWidget(btn)

        # 🔹 Add nice spacing and padding
        layout.setContentsMargins(70, 40, 70, 40)
        layout.setSpacing(20)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def start_detection(self):
        try:
            detect_script = os.path.join(os.path.dirname(__file__), "realtime_detect.py")
            subprocess.Popen([sys.executable, detect_script])
            QMessageBox.information(self, "Started", "Vehicle Detection has Started!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to start detection:\n{e}")

    def open_snapshots(self):
        """Opens the snapshot folder."""
        try:
            snapshot_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "snapshots")
            if not os.path.exists(snapshot_dir):
                QMessageBox.warning(self, "Not Found", "Snapshots folder not found!")
                return
            os.startfile(snapshot_dir)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open folder:\n{e}")

    def view_users(self):
        """Show all users from detections.db in a popup table."""
        db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "detections.db")
        if not os.path.exists(db_path):
            QMessageBox.warning(self, "Database Missing", "detections.db not found!")
            return

        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        try:
            cur.execute("SELECT username FROM users")
            users = cur.fetchall()
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to fetch users:\n{e}")
            return

        # 🔹 User table popup
        dialog = QDialog(self)
        dialog.setWindowTitle("Registered Users")
        dialog.setGeometry(450, 300, 400, 300)

        table = QTableWidget()
        table.setColumnCount(1)
        table.setHorizontalHeaderLabels(["Username"])
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setStyleSheet(self.dark_mode_style())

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

    def dark_mode_style(self):
        return """
        QMainWindow, QDialog {
            background-color: #121212;
        }
        QPushButton {
            background-color: #1e1e1e;
            color: white;
            border-radius: 8px;
            font-size: 15px;
            font-weight: bold;
            padding: 10px;
        }
        QPushButton:hover {
            background-color: #2c2c2c;
        }
        QPushButton:pressed {
            background-color: #333333;
        }
        QMessageBox {
            background-color: #202020;
            color: white;
        }
        QTableWidget {
            background-color: #1c1c1c;
            color: white;
            gridline-color: #333;
        }
        QHeaderView::section {
            background-color: #2a2a2a;
            color: white;
        }
        QLabel {
            color: white;
            font-size: 15px;
        }
        """

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow("TestUser")
    window.show()
    sys.exit(app.exec_())

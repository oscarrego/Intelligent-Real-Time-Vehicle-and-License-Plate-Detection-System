import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
)
from PyQt5.QtCore import Qt
from app.database import DatabaseHelper
from app.main_window import MainWindow


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.db = DatabaseHelper()
        self.setWindowTitle("Login - Vehicle Detection System")

        # 🔹 Medium-sized window for better readability
        self.setGeometry(500, 250, 500, 350)

        self.setStyleSheet(self.dark_mode_style())
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()

        self.label = QLabel("🔐 Please login or register")
        self.label.setAlignment(Qt.AlignCenter)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Enter Username")

        self.password = QLineEdit()
        self.password.setPlaceholderText("Enter Password")
        self.password.setEchoMode(QLineEdit.Password)

        self.login_btn = QPushButton("Login")
        self.register_btn = QPushButton("Register")

        self.login_btn.clicked.connect(self.login_user)
        self.register_btn.clicked.connect(self.register_user)

        layout.addWidget(self.label)
        layout.addWidget(self.username)
        layout.addWidget(self.password)
        layout.addWidget(self.login_btn)
        layout.addWidget(self.register_btn)

        # 🔹 Add some breathing room around elements
        layout.setContentsMargins(50, 30, 50, 30)
        layout.setSpacing(15)

        self.setLayout(layout)

    def login_user(self):
        uname = self.username.text().strip()
        pwd = self.password.text().strip()

        if self.db.validate_user(uname, pwd):
            QMessageBox.information(self, "Success", f"Welcome back, {uname}!")
            self.open_main_window(uname)
        else:
            QMessageBox.warning(self, "Failed", "Invalid username or password.")

    def register_user(self):
        uname = self.username.text().strip()
        pwd = self.password.text().strip()

        if not uname or not pwd:
            QMessageBox.warning(self, "Error", "Please enter username and password.")
            return

        if self.db.register_user(uname, pwd):
            QMessageBox.information(self, "Success", "Account created successfully! Please log in.")
        else:
            QMessageBox.warning(self, "Error", "Username already exists!")

    def open_main_window(self, username):
        self.main_window = MainWindow(username)
        self.main_window.show()
        self.close()

    def dark_mode_style(self):
        return """
        QWidget {
            background-color: #121212;
            color: white;
            font-family: Segoe UI;
            font-size: 14px;
        }
        QPushButton {
            background-color: #1e1e1e;
            color: white;
            border-radius: 8px;
            padding: 8px;
        }
        QPushButton:hover {
            background-color: #2c2c2c;
        }
        QLineEdit {
            background-color: #1e1e1e;
            color: white;
            border: 1px solid #333;
            border-radius: 6px;
            padding: 6px;
        }
        QMessageBox {
            background-color: #202020;
            color: white;
        }
        QLabel {
            color: white;
            font-size: 16px;
            font-weight: bold;
        }
        """

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec_())

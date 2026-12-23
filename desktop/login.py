import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from authentication.password_manager import PasswordManager
from utils.logger import get_logger

logger = get_logger("LoginDialog")

class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("NetGuard – Authentication Required")
        self.setFixedSize(400, 220)
        self.setModal(True)
        self.verified_password = ""

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Header Title
        title_label = QLabel("Reconfiguration Authentication")
        title_font = QFont("Segoe UI", 12, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #005A9E;")
        layout.addWidget(title_label)

        # Subtitle instructions
        desc_label = QLabel("Enter the common office password to modify authorized network settings:")
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #555555; font-size: 11px;")
        layout.addWidget(desc_label)

        # Password Input
        self.pwd_input = QLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.Password)
        self.pwd_input.setPlaceholderText("Enter common password...")
        self.pwd_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #CCCCCC;
                border-radius: 4px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #005A9E;
            }
        """)
        self.pwd_input.returnPressed.connect(self._handle_verify)
        layout.addWidget(self.pwd_input)

        # Buttons Layout
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 16px;
                background-color: #E1E1E1;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #D4D4D4; }
        """)
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)

        self.verify_btn = QPushButton("Authenticate")
        self.verify_btn.setCursor(Qt.PointingHandCursor)
        self.verify_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 16px;
                background-color: #005A9E;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #004578; }
        """)
        self.verify_btn.clicked.connect(self._handle_verify)
        btn_layout.addWidget(self.verify_btn)

        layout.addLayout(btn_layout)

    def _handle_verify(self):
        entered = self.pwd_input.text().strip()
        if not entered:
            QMessageBox.warning(self, "Validation Error", "Please enter the office password.")
            return

        if PasswordManager.verify_password(entered):
            self.verified_password = entered
            self.accept()
        else:
            QMessageBox.critical(self, "Access Denied", "Incorrect common office password.")
            self.pwd_input.clear()
            self.pwd_input.setFocus()

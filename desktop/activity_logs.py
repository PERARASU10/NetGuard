import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from database.history_manager import HistoryManager

class ActivityLogsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("NetGuard – Activity & Audit Logs")
        self.resize(750, 480)
        self.history_mgr = HistoryManager()

        self._init_ui()
        self._load_logs()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # Header bar
        header_layout = QHBoxLayout()
        title_label = QLabel("Activity & Audit Logs")
        title_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        title_label.setStyleSheet("color: #005A9E;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search logs...")
        self.search_input.setFixedWidth(220)
        self.search_input.setStyleSheet("padding: 4px 8px; border: 1px solid #CCC; border-radius: 4px;")
        self.search_input.textChanged.connect(self._load_logs)
        header_layout.addWidget(self.search_input)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setStyleSheet("padding: 5px 12px; background-color: #005A9E; color: white; border: none; border-radius: 4px;")
        self.refresh_btn.clicked.connect(self._load_logs)
        header_layout.addWidget(self.refresh_btn)

        layout.addLayout(header_layout)

        # Log Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Timestamp", "Component", "Action", "Result", "Details"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #CCCCCC;
                gridline-color: #E5E5E5;
                font-size: 11px;
            }
            QHeaderView::section {
                background-color: #F0F4F8;
                padding: 4px;
                border: 1px solid #D0D0D0;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.table)

        # Close button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("padding: 6px 16px; background-color: #E1E1E1; border-radius: 4px;")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _load_logs(self):
        query = self.search_input.text().strip()
        logs = self.history_mgr.get_activity_logs(limit=150, search_query=query if query else None)

        self.table.setRowCount(len(logs))
        for row, entry in enumerate(logs):
            self.table.setItem(row, 0, QTableWidgetItem(entry.timestamp))
            self.table.setItem(row, 1, QTableWidgetItem(entry.component))
            self.table.setItem(row, 2, QTableWidgetItem(entry.action))

            res_item = QTableWidgetItem(entry.result)
            if entry.result in ("Success", "Match"):
                res_item.setForeground(QColor("#107C41"))  # Green
            elif entry.result in ("Detected", "Restored", "Warning"):
                res_item.setForeground(QColor("#C77800"))  # Orange/Amber
            elif entry.result in ("Failed", "Denied", "Error"):
                res_item.setForeground(QColor("#A80000"))  # Red
            self.table.setItem(row, 3, res_item)

            self.table.setItem(row, 4, QTableWidgetItem(entry.details or ""))

import os
import sys
from pathlib import Path
from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PySide6.QtGui import QIcon, QPixmap, QColor, QPainter
from PySide6.QtCore import Qt, QObject, Signal
from utils.logger import get_logger

logger = get_logger("TrayIcon")

class NetGuardTrayIcon(QSystemTrayIcon):
    open_dashboard_requested = Signal()
    trigger_check_requested = Signal()
    open_logs_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setToolTip("NetGuard – Network Protection Active")
        self._init_icon()
        self._init_menu()

        self.activated.connect(self._on_tray_activated)

    def _init_icon(self):
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
        if icon_path.exists():
            self.setIcon(QIcon(str(icon_path)))
        else:
            # Create a clean programmatic shield icon if image file is missing
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setBrush(QColor("#005A9E"))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(2, 2, 28, 28, 6, 6)
            painter.setBrush(QColor("white"))
            painter.drawText(pixmap.rect(), Qt.MiddleCenter, "NG")
            painter.end()
            self.setIcon(QIcon(pixmap))

    def _init_menu(self):
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: white;
                border: 1px solid #CCCCCC;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 20px;
                font-family: 'Segoe UI';
                font-size: 11px;
            }
            QMenu::item:selected {
                background-color: #005A9E;
                color: white;
            }
        """)

        action_open = menu.addAction("Open NetGuard Dashboard")
        action_open.triggered.connect(self.open_dashboard_requested.emit)

        action_check = menu.addAction("Run Restoration Check")
        action_check.triggered.connect(self.trigger_check_requested.emit)

        action_logs = menu.addAction("Activity & Audit Logs")
        action_logs.triggered.connect(self.open_logs_requested.emit)

        menu.addSeparator()

        action_exit = menu.addAction("Exit NetGuard")
        action_exit.triggered.connect(QApplication.instance().quit)

        self.setContextMenu(menu)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.open_dashboard_requested.emit()

    def show_notification(self, title: str, message: str, icon_type=QSystemTrayIcon.Information):
        """Displays a Windows System Tray balloon notification."""
        if self.isSystemTrayAvailable():
            self.showMessage(title, message, icon_type, 3000)

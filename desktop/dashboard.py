import sys
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QGroupBox, QFormLayout, QMessageBox, QApplication
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor
from database.profile_manager import ProfileManager
from database.models import UserRegistration, NetworkProfile
from authentication.ipc_client import IPCClient
from desktop.login import LoginDialog
from desktop.reconfigure import ReconfigureDialog
from desktop.activity_logs import ActivityLogsDialog
from network.adapter_manager import AdapterManager
from network.proxy_manager import ProxyManager
from utils.logger import get_logger

logger = get_logger("Dashboard")

class DashboardWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NetGuard – Network Configuration Protection")
        self.resize(850, 580)
        self.profile_mgr = ProfileManager()

        self._init_ui()
        self._load_dashboard_data()

        # Poll status every 5 seconds
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._load_dashboard_data)
        self.timer.start(5000)

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Header Bar
        header_frame = QFrame()
        header_frame.setStyleSheet("background-color: #005A9E; border-radius: 6px;")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(15, 12, 15, 12)

        app_title = QLabel("NetGuard System Dashboard")
        app_title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        app_title.setStyleSheet("color: white;")
        header_layout.addWidget(app_title)

        header_layout.addStretch()

        # Protection Status Badge
        self.status_badge = QLabel("Protection Status: Loading...")
        self.status_badge.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.status_badge.setStyleSheet("""
            QLabel {
                background-color: #E1E1E1;
                color: #333;
                padding: 6px 14px;
                border-radius: 12px;
            }
        """)
        header_layout.addWidget(self.status_badge)

        main_layout.addWidget(header_frame)

        # Main Content Layout (Two Columns)
        content_layout = QHBoxLayout()
        content_layout.setSpacing(15)

        # Left Column: User & Computer Information
        user_group = QGroupBox("Registered Computer Information")
        user_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        user_layout = QFormLayout(user_group)
        user_layout.setLabelAlignment(Qt.AlignRight)

        self.lbl_user_name = QLabel("—")
        self.lbl_user_role = QLabel("—")
        self.lbl_user_dept = QLabel("—")
        self.lbl_comp_name = QLabel("—")
        self.lbl_reg_date = QLabel("—")

        user_layout.addRow("Registered User:", self.lbl_user_name)
        user_layout.addRow("User Role:", self.lbl_user_role)
        user_layout.addRow("Department:", self.lbl_user_dept)
        user_layout.addRow("Computer Name:", self.lbl_comp_name)
        user_layout.addRow("Registration Date:", self.lbl_reg_date)

        content_layout.addWidget(user_group, stretch=1)

        # Right Column: Network & Proxy Profile Status
        net_group = QGroupBox("Network Profile & Current Configuration")
        net_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        net_layout = QFormLayout(net_group)
        net_layout.setLabelAlignment(Qt.AlignRight)

        self.lbl_adapter = QLabel("—")
        self.lbl_ip_mode = QLabel("—")
        self.lbl_ip_status = QLabel("—")
        self.lbl_gateway = QLabel("—")
        self.lbl_dns = QLabel("—")
        self.lbl_proxy = QLabel("—")

        net_layout.addRow("Ethernet Adapter:", self.lbl_adapter)
        net_layout.addRow("IP Mode:", self.lbl_ip_mode)
        net_layout.addRow("Registered vs Current IP:", self.lbl_ip_status)
        net_layout.addRow("Default Gateway:", self.lbl_gateway)
        net_layout.addRow("DNS Servers:", self.lbl_dns)
        net_layout.addRow("Proxy Configuration:", self.lbl_proxy)

        content_layout.addWidget(net_group, stretch=2)

        main_layout.addLayout(content_layout)

        # Bottom Action Bar
        action_layout = QHBoxLayout()
        action_layout.setSpacing(10)

        btn_style = """
            QPushButton {
                padding: 8px 16px;
                background-color: #F0F4F8;
                border: 1px solid #CCCCCC;
                border-radius: 4px;
                font-weight: bold;
                color: #005A9E;
            }
            QPushButton:hover {
                background-color: #E1EAF2;
                border-color: #005A9E;
            }
        """

        self.btn_view_config = QPushButton("Refresh Status")
        self.btn_view_config.setStyleSheet(btn_style)
        self.btn_view_config = QPushButton("Refresh Status")
        self.btn_view_config.setStyleSheet(btn_style)
        self.btn_view_config.clicked.connect(self._load_dashboard_data)
        action_layout.addWidget(self.btn_view_config)

        self.btn_reconfigure = QPushButton("Reconfigure")
        self.btn_reconfigure.setStyleSheet("""
            QPushButton {
                padding: 8px 18px;
                background-color: #005A9E;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #004578; }
        """)
        self.btn_reconfigure.clicked.connect(self._on_reconfigure_clicked)
        action_layout.addWidget(self.btn_reconfigure)

        self.btn_logs = QPushButton("Activity Logs")
        self.btn_logs.setStyleSheet(btn_style)
        self.btn_logs.clicked.connect(self._on_activity_logs_clicked)
        action_layout.addWidget(self.btn_logs)

        self.btn_about = QPushButton("About NetGuard")
        self.btn_about.setStyleSheet(btn_style)
        self.btn_about.clicked.connect(self._on_about_clicked)
        action_layout.addWidget(self.btn_about)

        action_layout.addStretch()

        self.btn_exit = QPushButton("Exit")
        self.btn_exit.setStyleSheet("""
            QPushButton {
                padding: 8px 16px;
                background-color: #D9534F;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #C9302C; }
        """)
        self.btn_exit.clicked.connect(QApplication.instance().quit)
        action_layout.addWidget(self.btn_exit)

        main_layout.addLayout(action_layout)

    def _load_dashboard_data(self):
        user = self.profile_mgr.get_user_registration()
        profile = self.profile_mgr.get_registered_profile()

        if user:
            self.lbl_user_name.setText(user.full_name)
            self.lbl_user_role.setText(user.role)
            self.lbl_user_dept.setText(user.department)
            self.lbl_comp_name.setText(user.computer_name)
            self.lbl_reg_date.setText(user.registered_date)

        if profile:
            self.lbl_adapter.setText(f"{profile.adapter_name} ({profile.mac_address})")
            self.lbl_ip_mode.setText(profile.ip_mode)

            # Fetch live settings
            live_net = AdapterManager.get_adapter_details(profile.adapter_guid)
            live_proxy = ProxyManager.get_current_proxy()

            reg_ip = profile.ip_address if profile.ip_mode == "Static" else "DHCP"
            live_ip = live_net.get("ip_address", "Unknown")
            self.lbl_ip_status.setText(f"Reg: {reg_ip}  |  Current: {live_ip}")

            self.lbl_gateway.setText(f"Reg: {profile.gateway or 'None'} | Current: {live_net.get('gateway', 'None')}")
            self.lbl_dns.setText(f"Primary: {profile.primary_dns or 'None'} | Secondary: {profile.secondary_dns or 'None'}")

            proxy_str = f"Enabled ({profile.proxy_address}:{profile.proxy_port})" if profile.proxy_enabled else "Disabled"
            self.lbl_proxy.setText(proxy_str)

        # Query Service Protection Status via IPC
        status_resp = IPCClient.get_status()
        prot_status = status_resp.get("protection_status", "Match")

        self._update_status_badge(prot_status)

    def _update_status_badge(self, status: str):
        if status in ("Match", "SUCCESS"):
            self.status_badge.setText("Protection Status: MATCH (Protected)")
            self.status_badge.setStyleSheet("background-color: #107C41; color: white; padding: 6px 14px; border-radius: 12px; font-weight: bold;")
        elif status == "Restored":
            self.status_badge.setText("Protection Status: RESTORED")
            self.status_badge.setStyleSheet("background-color: #C77800; color: white; padding: 6px 14px; border-radius: 12px; font-weight: bold;")
        elif status == "Changed":
            self.status_badge.setText("Protection Status: MISMATCH DETECTED")
            self.status_badge.setStyleSheet("background-color: #D9534F; color: white; padding: 6px 14px; border-radius: 12px; font-weight: bold;")
        else:
            self.status_badge.setText(f"Protection Status: {status}")
            self.status_badge.setStyleSheet("background-color: #555555; color: white; padding: 6px 14px; border-radius: 12px; font-weight: bold;")

    def _on_reconfigure_clicked(self):
        login_dlg = LoginDialog(self)
        if login_dlg.exec() == LoginDialog.Accepted:
            pwd = login_dlg.verified_password
            current_profile = self.profile_mgr.get_registered_profile()
            reconfig_dlg = ReconfigureDialog(current_profile, pwd, self)
            if reconfig_dlg.exec() == ReconfigureDialog.Accepted:
                self._load_dashboard_data()

    def _on_activity_logs_clicked(self):
        logs_dlg = ActivityLogsDialog(self)
        logs_dlg.exec()

    def _on_about_clicked(self):
        QMessageBox.about(
            self,
            "About NetGuard",
            "<h3>NetGuard v1.0</h3>"
            "<p>Windows Network Configuration Protection & Restoration System</p>"
            "<p>Ensures that registered network and proxy configurations remain authorized and protected across Windows startups.</p>"
        )

    def closeEvent(self, event):
        """Hides the dashboard window to System Tray instead of closing the application."""
        event.ignore()
        self.hide()
        if hasattr(self, 'tray_icon') and self.tray_icon:
            self.tray_icon.show_notification(
                "NetGuard Protection Active",
                "NetGuard is running in the background to protect your network settings."
            )

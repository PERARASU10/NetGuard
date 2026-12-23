import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QRadioButton, QCheckBox, QGroupBox, QFormLayout,
    QMessageBox, QScrollArea, QWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from authentication.ipc_client import IPCClient
from network.network_validator import validate_network_profile_dict
from network.adapter_manager import AdapterManager
from database.models import NetworkProfile
from utils.logger import get_logger

logger = get_logger("ReconfigureDialog")

class ReconfigureDialog(QDialog):
    def __init__(self, current_profile: NetworkProfile, password: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("NetGuard – Network Reconfiguration")
        self.resize(520, 640)
        self.current_profile = current_profile
        self.password = password

        self._init_ui()
        self._populate_current_data()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(15)

        # Header Title
        header_title = QLabel("Authorised Network Reconfiguration")
        header_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        header_title.setStyleSheet("color: #005A9E;")
        layout.addWidget(header_title)

        desc = QLabel("Update the authorised network and proxy settings for this computer. Changes will be saved as the new restoration baseline.")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #555555; font-size: 11px;")
        layout.addWidget(desc)

        # --- IP Configuration Section ---
        ip_group = QGroupBox("IP Configuration")
        ip_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        ip_layout = QVBoxLayout(ip_group)

        mode_layout = QHBoxLayout()
        self.radio_static = QRadioButton("Static IP")
        self.radio_dhcp = QRadioButton("DHCP (Obtain Automatically)")
        self.radio_static.setChecked(True)
        self.radio_static.toggled.connect(self._toggle_ip_fields)
        mode_layout.addWidget(self.radio_static)
        mode_layout.addWidget(self.radio_dhcp)
        ip_layout.addLayout(mode_layout)

        form_ip = QFormLayout()
        form_ip.setLabelAlignment(Qt.AlignRight)

        self.input_ip = QLineEdit()
        self.input_subnet = QLineEdit()
        self.input_gateway = QLineEdit()
        self.input_pdns = QLineEdit()
        self.input_sdns = QLineEdit()

        self.input_ip.setPlaceholderText("e.g. 10.241.59.23")
        self.input_subnet.setPlaceholderText("e.g. 255.255.255.0")
        self.input_gateway.setPlaceholderText("e.g. 10.241.59.1")
        self.input_pdns.setPlaceholderText("e.g. 8.8.8.8")
        self.input_sdns.setPlaceholderText("e.g. 8.8.4.4 (Optional)")

        form_ip.addRow("IPv4 Address:", self.input_ip)
        form_ip.addRow("Subnet Mask:", self.input_subnet)
        form_ip.addRow("Default Gateway:", self.input_gateway)
        form_ip.addRow("Primary DNS:", self.input_pdns)
        form_ip.addRow("Secondary DNS:", self.input_sdns)
        ip_layout.addLayout(form_ip)

        layout.addWidget(ip_group)

        # --- Proxy Configuration Section ---
        proxy_group = QGroupBox("Proxy Configuration")
        proxy_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        proxy_layout = QVBoxLayout(proxy_group)

        self.chk_proxy = QCheckBox("Enable Proxy Server")
        self.chk_proxy.toggled.connect(self._toggle_proxy_fields)
        proxy_layout.addWidget(self.chk_proxy)

        form_proxy = QFormLayout()
        form_proxy.setLabelAlignment(Qt.AlignRight)

        self.input_proxy_addr = QLineEdit()
        self.input_proxy_port = QLineEdit()
        self.input_proxy_bypass = QLineEdit()

        self.input_proxy_addr.setPlaceholderText("e.g. 172.31.11.110")
        self.input_proxy_port.setPlaceholderText("e.g. 8002")
        self.input_proxy_bypass.setPlaceholderText("e.g. <local>;10.* (Optional)")

        form_proxy.addRow("Proxy Address:", self.input_proxy_addr)
        form_proxy.addRow("Proxy Port:", self.input_proxy_port)
        form_proxy.addRow("Bypass List:", self.input_proxy_bypass)
        proxy_layout.addLayout(form_proxy)

        layout.addWidget(proxy_group)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        # Actions Layout
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet("padding: 6px 16px; background-color: #E1E1E1; border: none; border-radius: 4px;")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        self.apply_btn = QPushButton("Apply & Save Profile")
        self.apply_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 18px;
                background-color: #005A9E;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #004578; }
        """)
        self.apply_btn.clicked.connect(self._handle_apply)
        btn_layout.addWidget(self.apply_btn)

        main_layout.addLayout(btn_layout)

    def _populate_current_data(self):
        if not self.current_profile:
            return

        if self.current_profile.ip_mode == "DHCP":
            self.radio_dhcp.setChecked(True)
        else:
            self.radio_static.setChecked(True)

        self.input_ip.setText(self.current_profile.ip_address or "")
        self.input_subnet.setText(self.current_profile.subnet_mask or "255.255.255.0")
        self.input_gateway.setText(self.current_profile.gateway or "")
        self.input_pdns.setText(self.current_profile.primary_dns or "")
        self.input_sdns.setText(self.current_profile.secondary_dns or "")

        self.chk_proxy.setChecked(self.current_profile.proxy_enabled)
        self.input_proxy_addr.setText(self.current_profile.proxy_address or "")
        if self.current_profile.proxy_port:
            self.input_proxy_port.setText(str(self.current_profile.proxy_port))
        self.input_proxy_bypass.setText(self.current_profile.proxy_bypass or "")

        self._toggle_ip_fields()
        self._toggle_proxy_fields()

    def _toggle_ip_fields(self):
        is_static = self.radio_static.isChecked()
        self.input_ip.setEnabled(is_static)
        self.input_subnet.setEnabled(is_static)
        self.input_gateway.setEnabled(is_static)
        self.input_pdns.setEnabled(is_static)
        self.input_sdns.setEnabled(is_static)

    def _toggle_proxy_fields(self):
        enabled = self.chk_proxy.isChecked()
        self.input_proxy_addr.setEnabled(enabled)
        self.input_proxy_port.setEnabled(enabled)
        self.input_proxy_bypass.setEnabled(enabled)

    def _handle_apply(self):
        # Build network profile dict
        profile_dict = {
            "adapter_guid": self.current_profile.adapter_guid if self.current_profile else "",
            "adapter_name": self.current_profile.adapter_name if self.current_profile else "Ethernet",
            "mac_address": self.current_profile.mac_address if self.current_profile else "",
            "ip_mode": "Static" if self.radio_static.isChecked() else "DHCP",
            "ip_address": self.input_ip.text().strip() if self.radio_static.isChecked() else None,
            "subnet_mask": self.input_subnet.text().strip() if self.radio_static.isChecked() else None,
            "gateway": self.input_gateway.text().strip() if self.radio_static.isChecked() else None,
            "primary_dns": self.input_pdns.text().strip() if self.radio_static.isChecked() else None,
            "secondary_dns": self.input_sdns.text().strip() if self.radio_static.isChecked() else None,
            "proxy_enabled": self.chk_proxy.isChecked(),
            "proxy_address": self.input_proxy_addr.text().strip() if self.chk_proxy.isChecked() else None,
            "proxy_port": int(self.input_proxy_port.text().strip()) if (self.chk_proxy.isChecked() and self.input_proxy_port.text().strip().isdigit()) else None,
            "proxy_bypass": self.input_proxy_bypass.text().strip() if self.chk_proxy.isChecked() else None
        }

        # Client-side validation
        valid, errs = validate_network_profile_dict(profile_dict, check_conflict=True)
        if not valid:
            QMessageBox.warning(self, "Validation Error", "\n".join(errs))
            return

        # Submit to service via IPC
        self.apply_btn.setEnabled(False)
        self.apply_btn.setText("Applying Settings...")

        resp = IPCClient.reconfigure(password=self.password, new_profile=profile_dict)
        self.apply_btn.setEnabled(True)
        self.apply_btn.setText("Apply & Save Profile")

        if resp.get("status") == "SUCCESS":
            QMessageBox.information(self, "Success", "Authorised reconfiguration applied and saved successfully.")
            self.accept()
        else:
            err_msg = resp.get("message", "Unknown error during reconfiguration.")
            QMessageBox.critical(self, "Reconfiguration Failed", f"Failed to apply configuration:\n{err_msg}")

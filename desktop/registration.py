import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QRadioButton, QCheckBox, QGroupBox, QFormLayout,
    QComboBox, QMessageBox, QScrollArea, QWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from network.adapter_manager import AdapterManager
from network.network_validator import validate_network_profile_dict
from authentication.ipc_client import IPCClient
from utils.logger import get_logger

logger = get_logger("RegistrationWizard")

class RegistrationWizard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("NetGuard – Initial Computer Registration")
        self.resize(550, 680)

        self.detected_adapters = []
        self._init_ui()
        self._load_adapters()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(15)

        # Header Title
        title_label = QLabel("Computer Registration & Protection Setup")
        title_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title_label.setStyleSheet("color: #005A9E;")
        layout.addWidget(title_label)

        subtitle = QLabel("Register this computer with NetGuard to establish its authorized network configuration baseline.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #555555; font-size: 11px;")
        layout.addWidget(subtitle)

        # 1. User Information Group
        user_group = QGroupBox("1. Registered User & Computer Details")
        user_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        user_form = QFormLayout(user_group)

        self.input_fullname = QLineEdit()
        self.input_role = QLineEdit()
        self.input_dept = QLineEdit()
        self.input_compname = QLineEdit()

        self.input_fullname.setPlaceholderText("e.g. Arun Kumar")
        self.input_role.setPlaceholderText("e.g. Data Entry Operator")
        self.input_dept.setPlaceholderText("e.g. Administration")
        self.input_compname.setPlaceholderText("e.g. PC-01")

        user_form.addRow("Full Name:", self.input_fullname)
        user_form.addRow("User Role:", self.input_role)
        user_form.addRow("Department:", self.input_dept)
        user_form.addRow("Computer Name:", self.input_compname)
        layout.addWidget(user_group)

        # 2. Ethernet Adapter Selection
        adapter_group = QGroupBox("2. Target Network Adapter")
        adapter_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        adapter_layout = QVBoxLayout(adapter_group)

        self.combo_adapter = QComboBox()
        self.combo_adapter.currentIndexChanged.connect(self._on_adapter_selected)
        adapter_layout.addWidget(self.combo_adapter)
        layout.addWidget(adapter_group)

        # 3. Network Configuration
        net_group = QGroupBox("3. Authorised Network Configuration")
        net_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        net_layout = QVBoxLayout(net_group)

        mode_layout = QHBoxLayout()
        self.radio_static = QRadioButton("Static IP")
        self.radio_dhcp = QRadioButton("DHCP")
        self.radio_static.setChecked(True)
        self.radio_static.toggled.connect(self._toggle_ip_fields)
        mode_layout.addWidget(self.radio_static)
        mode_layout.addWidget(self.radio_dhcp)
        net_layout.addLayout(mode_layout)

        form_ip = QFormLayout()
        self.input_ip = QLineEdit()
        self.input_subnet = QLineEdit()
        self.input_gateway = QLineEdit()
        self.input_pdns = QLineEdit()
        self.input_sdns = QLineEdit()

        form_ip.addRow("IPv4 Address:", self.input_ip)
        form_ip.addRow("Subnet Mask:", self.input_subnet)
        form_ip.addRow("Default Gateway:", self.input_gateway)
        form_ip.addRow("Primary DNS:", self.input_pdns)
        form_ip.addRow("Secondary DNS:", self.input_sdns)
        net_layout.addLayout(form_ip)
        layout.addWidget(net_group)

        # 4. Proxy Configuration
        proxy_group = QGroupBox("4. Proxy Configuration")
        proxy_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        proxy_layout = QVBoxLayout(proxy_group)

        self.chk_proxy = QCheckBox("Enable Proxy")
        self.chk_proxy.toggled.connect(self._toggle_proxy_fields)
        proxy_layout.addWidget(self.chk_proxy)

        form_proxy = QFormLayout()
        self.input_proxy_addr = QLineEdit()
        self.input_proxy_port = QLineEdit()
        self.input_proxy_bypass = QLineEdit()

        form_proxy.addRow("Proxy Address:", self.input_proxy_addr)
        form_proxy.addRow("Proxy Port:", self.input_proxy_port)
        form_proxy.addRow("Bypass List:", self.input_proxy_bypass)
        proxy_layout.addLayout(form_proxy)
        layout.addWidget(proxy_group)

        # 5. Security & Common Password Setup
        pwd_group = QGroupBox("5. Security & Common Password Setup")
        pwd_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
        pwd_form = QFormLayout(pwd_group)

        self.input_pwd = QLineEdit()
        self.input_pwd.setEchoMode(QLineEdit.Password)
        self.input_pwd_confirm = QLineEdit()
        self.input_pwd_confirm.setEchoMode(QLineEdit.Password)

        pwd_form.addRow("Common Office Password:", self.input_pwd)
        pwd_form.addRow("Confirm Password:", self.input_pwd_confirm)
        layout.addWidget(pwd_group)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.register_btn = QPushButton("Complete Computer Registration")
        self.register_btn.setStyleSheet("""
            QPushButton {
                padding: 8px 22px;
                background-color: #005A9E;
                color: white;
                font-weight: bold;
                font-size: 12px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #004578; }
        """)
        self.register_btn.clicked.connect(self._handle_register)
        btn_layout.addWidget(self.register_btn)

        main_layout.addLayout(btn_layout)

    def _load_adapters(self):
        self.detected_adapters = AdapterManager.list_ethernet_adapters()
        self.combo_adapter.clear()

        for idx, adapter in enumerate(self.detected_adapters):
            display_text = f"{adapter.get('name')} ({adapter.get('mac')}) - {adapter.get('ip_address', 'No IP')}"
            self.combo_adapter.addItem(display_text, idx)

        if self.detected_adapters:
            self.combo_adapter.setCurrentIndex(0)
            self._on_adapter_selected(0)

    def _on_adapter_selected(self, index: int):
        if 0 <= index < len(self.detected_adapters):
            ad = self.detected_adapters[index]
            self.input_ip.setText(ad.get("ip_address") or "10.241.59.23")
            self.input_subnet.setText(ad.get("subnet_mask") or "255.255.255.0")
            self.input_gateway.setText(ad.get("gateway") or "10.241.59.1")
            self.input_pdns.setText(ad.get("primary_dns") or "8.8.8.8")
            self.input_sdns.setText(ad.get("secondary_dns") or "8.8.4.4")

            self.chk_proxy.setChecked(ad.get("proxy_enabled", True))
            self.input_proxy_addr.setText(ad.get("proxy_address") or "172.31.11.110")
            self.input_proxy_port.setText(str(ad.get("proxy_port") or 8002))
            self.input_proxy_bypass.setText(ad.get("proxy_bypass") or "<local>")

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

    def _handle_register(self):
        fullname = self.input_fullname.text().strip()
        role = self.input_role.text().strip()
        dept = self.input_dept.text().strip()
        compname = self.input_compname.text().strip()

        pwd = self.input_pwd.text().strip()
        pwd_confirm = self.input_pwd_confirm.text().strip()

        if not (fullname and role and dept and compname):
            QMessageBox.warning(self, "Validation Error", "Please fill in all user & computer details.")
            return

        if not pwd or len(pwd) < 4:
            QMessageBox.warning(self, "Validation Error", "Common office password must be at least 4 characters.")
            return

        if pwd != pwd_confirm:
            QMessageBox.warning(self, "Validation Error", "Passwords do not match.")
            return

        selected_idx = self.combo_adapter.currentIndex()
        selected_adapter = self.detected_adapters[selected_idx] if 0 <= selected_idx < len(self.detected_adapters) else {}

        profile_dict = {
            "adapter_guid": selected_adapter.get("guid", ""),
            "adapter_name": selected_adapter.get("name", "Ethernet"),
            "mac_address": selected_adapter.get("mac", ""),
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

        valid, errs = validate_network_profile_dict(profile_dict)
        if not valid:
            QMessageBox.warning(self, "Validation Error", "\n".join(errs))
            return

        user_dict = {
            "full_name": fullname,
            "role": role,
            "department": dept,
            "computer_name": compname
        }

        resp = IPCClient.initial_register(user_details=user_dict, network_profile=profile_dict, password=pwd)

        if resp.get("status") == "SUCCESS":
            QMessageBox.information(self, "Registration Successful", "Computer registration completed successfully.")
            self.accept()
        else:
            QMessageBox.critical(self, "Registration Failed", resp.get("message", "Registration error."))

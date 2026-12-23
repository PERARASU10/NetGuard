from dataclasses import dataclass, asdict, field
from typing import Optional
from datetime import datetime

@dataclass
class UserRegistration:
    id: Optional[int] = None
    full_name: str = ""
    role: str = ""
    department: str = ""
    computer_name: str = ""
    registered_date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class NetworkProfile:
    id: Optional[int] = None
    adapter_guid: str = ""
    adapter_name: str = ""
    mac_address: str = ""
    ip_mode: str = "Static"  # "Static" or "DHCP"
    ip_address: Optional[str] = None
    subnet_mask: Optional[str] = None
    gateway: Optional[str] = None
    primary_dns: Optional[str] = None
    secondary_dns: Optional[str] = None
    proxy_enabled: bool = False
    proxy_address: Optional[str] = None
    proxy_port: Optional[int] = None
    proxy_bypass: Optional[str] = None
    updated_date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class ConfigurationHistory:
    id: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    old_config_json: Optional[str] = None
    new_config_json: str = "{}"
    change_reason: str = "Initial Registration"
    changed_by: str = "Administrator"
    result_status: str = "Success"

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class ActivityLogEntry:
    id: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    level: str = "INFO"
    component: str = "System"
    action: str = ""
    details: str = ""
    result: str = "Success"

    def to_dict(self) -> dict:
        return asdict(self)

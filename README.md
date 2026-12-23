# NetGuard

**Windows Network Configuration Protection & Restoration System**

NetGuard is a Windows-based network registration, startup monitoring, and automatic configuration restoration system. It protects authorized network settings (Static IPv4/DHCP, Subnet Mask, Default Gateway, Primary/Secondary DNS, and WinINET/WinHTTP Proxy settings) against unauthorized manual changes.

---

## Features

- **Initial Computer Registration**: First-time wizard collecting user details, target Ethernet adapter, network configuration, and common office password.
- **Automatic Startup Restoration**: Background Windows Service (`NetGuardService.exe`) running under LocalSystem privileges automatically checks and restores registered network & proxy configurations at Windows boot with zero manual clicks required.
- **Dual-Layer Proxy Protection**: Syncs both user-level WinINET registry proxy settings and system-level WinHTTP proxy settings (`netsh winhttp`).
- **Password-Protected Reconfiguration**: Authorized administrators can update the registered network baseline using the Common Office Password.
- **System Tray Integration**: Operates silently in the Taskbar Hidden Icons area (`NetGuard.exe --minimized`).
- **Audit & Activity Logs**: Searchable, filterable audit log viewer tracking registration events, password attempts, mismatch detections, and restoration history in a local SQLite database (`C:\ProgramData\NetGuard\netguard.db`).

---

## Project Structure

```
NetGuard/
│
├── main.py                          # CLI & GUI Application entry point
├── requirements.txt                 # Dependencies (PySide6, pywin32, WMI, pytest)
├── .gitignore
├── README.md
│
├── desktop/                         # PySide6 Desktop GUI Application
│   ├── app.py                       # QApplication entry point & router
│   ├── dashboard.py                 # System Dashboard
│   ├── registration.py              # First-time Registration Wizard
│   ├── login.py                     # Common Password authentication dialog
│   ├── reconfigure.py               # Authorized Reconfiguration form
│   ├── activity_logs.py             # Activity & Audit Logs table
│   └── tray_icon.py                 # System Tray Icon & Context Menu
│
├── service/                         # Windows Service & Restoration Engine
│   ├── windows_service.py           # pywin32 win32serviceutil Service entry point
│   ├── startup_manager.py           # Adapter boot readiness detector
│   ├── restoration_engine.py       # Mismatch detection & profile restoration engine
│   ├── ipc_server.py                # Named Pipe IPC server (\\.\pipe\NetGuardIPC)
│   └── service_auth.py              # Service-side password validator
│
├── network/                         # Low-Level Network & Proxy Management Layer
│   ├── adapter_manager.py           # Ethernet adapter discovery
│   ├── ip_manager.py                # Static IPv4 / DHCP configuration
│   ├── dns_manager.py               # DNS configuration
│   ├── proxy_manager.py             # WinINET & WinHTTP dual-layer proxy manager
│   └── network_validator.py         # Network syntax & ping conflict validator
│
├── database/                        # Local SQLite Database Layer
│   ├── db_manager.py                # SQLite connection pool & DDL schema initializer
│   ├── models.py                    # Data transfer objects / dataclasses
│   ├── profile_manager.py           # CRUD operations for registered profiles
│   └── history_manager.py           # Audit history and log recorder
│
├── authentication/                  # Security & Security Utilities
│   ├── password_manager.py          # PBKDF2-HMAC-SHA256 password hashing
│   └── ipc_client.py                # Named Pipe IPC client with local fallback
│
├── installer/                       # Packaging & Distribution
│   ├── netguard_gui.spec            # PyInstaller spec for NetGuard.exe
│   ├── netguard_service.spec        # PyInstaller spec for NetGuardService.exe
│   └── setup.iss                    # Inno Setup Installer script
│
└── tests/                           # Test Suite
    ├── test_authentication.py
    ├── test_database.py
    ├── test_network_validator.py
    └── test_restoration_engine.py
```

---

## Development Setup

### 1. Install Dependencies
```powershell
python -m pip install -r requirements.txt
```

### 2. Run Test Suite
```powershell
python -m pytest tests/
```

### 3. Launch Application
```powershell
python main.py
```

---

## Building Executables & Installer

### Build Executables with PyInstaller:
```powershell
python -m PyInstaller --noconfirm installer/netguard_gui.spec
python -m PyInstaller --noconfirm installer/netguard_service.spec
```
Generated executables will be available in `dist/`:
- `dist/NetGuard.exe`
- `dist/NetGuardService.exe`

### Compile Windows Setup Installer:
Compile `installer/setup.iss` using Inno Setup Compiler to generate `dist/NetGuardSetup_v1.0.exe`.

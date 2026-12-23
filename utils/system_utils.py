import os
import sys
import ctypes
import subprocess
from pathlib import Path

# Base data directory for NetGuard
BASE_DATA_DIR = Path(os.environ.get("ProgramData", "C:\\ProgramData")) / "NetGuard"

def get_data_dir() -> Path:
    """Returns the base ProgramData directory for NetGuard."""
    return BASE_DATA_DIR

def get_db_path() -> Path:
    """Returns the path to the NetGuard SQLite database file."""
    return get_data_dir() / "netguard.db"

def get_config_dir() -> Path:
    """Returns the configuration directory path."""
    return get_data_dir() / "config"

def get_logs_dir() -> Path:
    """Returns the logs directory path."""
    return get_data_dir() / "logs"

def get_backups_dir() -> Path:
    """Returns the backups directory path."""
    return get_data_dir() / "backups"

def get_auth_hash_path() -> Path:
    """Returns the path to the stored authentication hash."""
    return get_config_dir() / "auth.hash"

def ensure_directories() -> None:
    """Ensures that all required NetGuard application directories exist."""
    dirs = [get_data_dir(), get_config_dir(), get_logs_dir(), get_backups_dir()]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

def is_admin() -> bool:
    """Checks whether the current process has administrator privileges on Windows."""
    try:
        if sys.platform == "win32":
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.getuid() == 0 # Fallback for POSIX dev/testing
    except Exception:
        return False

def apply_folder_permissions() -> bool:
    """
    Applies Windows ACLs to C:\\ProgramData\\NetGuard.
    Grants Administrators & SYSTEM Full Control, Users Modify access for DB & logs.
    Restricts config/auth.hash to Administrators & SYSTEM.
    """
    if sys.platform != "win32":
        return False

    target = str(get_data_dir())
    try:
        # Grant Users Modify (M) access on C:\ProgramData\NetGuard so SQLite DB and logs can be written
        cmd = [
            "icacls", target,
            "/grant:r", "*S-1-5-18:(OI)(CI)F",       # SYSTEM Full
            "/grant:r", "*S-1-5-32-544:(OI)(CI)F",   # Administrators Full
            "/grant:r", "*S-1-5-32-545:(OI)(CI)M"    # Users Modify (Read/Write)
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)

        # Restrict config directory if auth.hash exists
        auth_file = get_auth_hash_path()
        if auth_file.exists():
            subprocess.run([
                "icacls", str(auth_file),
                "/grant:r", "*S-1-5-18:F",
                "/grant:r", "*S-1-5-32-544:F",
                "/inheritance:r"
            ], capture_output=True, text=True, check=False)

        return res.returncode == 0
    except Exception:
        return False

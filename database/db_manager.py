import sqlite3
from typing import Optional
from pathlib import Path
from utils.system_utils import get_db_path, ensure_directories
from utils.logger import get_logger

logger = get_logger("DBManager")

from contextlib import contextmanager

class DBManager:
    _initialized_paths = set()

    def __init__(self, db_path: Optional[Path] = None):
        ensure_directories()
        self.db_path = str(db_path or get_db_path())
        self.init_db()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """Creates SQLite tables if they do not exist."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # 1. UserRegistration
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS UserRegistration (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    FullName TEXT NOT NULL,
                    Role TEXT NOT NULL,
                    Department TEXT NOT NULL,
                    ComputerName TEXT NOT NULL,
                    RegisteredDate TEXT NOT NULL
                );
                """)

                # 2. NetworkProfile
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS NetworkProfile (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    AdapterGUID TEXT NOT NULL UNIQUE,
                    AdapterName TEXT NOT NULL,
                    MACAddress TEXT NOT NULL,
                    IPMode TEXT NOT NULL,
                    IPAddress TEXT,
                    SubnetMask TEXT,
                    Gateway TEXT,
                    PrimaryDNS TEXT,
                    SecondaryDNS TEXT,
                    ProxyEnabled INTEGER NOT NULL,
                    ProxyAddress TEXT,
                    ProxyPort INTEGER,
                    ProxyBypass TEXT,
                    UpdatedDate TEXT NOT NULL
                );
                """)

                # 3. ConfigurationHistory
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS ConfigurationHistory (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Timestamp TEXT NOT NULL,
                    OldConfigJson TEXT,
                    NewConfigJson TEXT NOT NULL,
                    ChangeReason TEXT,
                    ChangedBy TEXT,
                    ResultStatus TEXT NOT NULL
                );
                """)

                # 4. ActivityLogs
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS ActivityLogs (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    Timestamp TEXT NOT NULL,
                    Level TEXT NOT NULL,
                    Component TEXT NOT NULL,
                    Action TEXT NOT NULL,
                    Details TEXT,
                    Result TEXT NOT NULL
                );
                """)

                conn.commit()
                if self.db_path not in DBManager._initialized_paths:
                    DBManager._initialized_paths.add(self.db_path)
                    logger.info("Database initialized successfully at %s", self.db_path)
        except Exception as e:
            logger.error("Failed to initialize database: %s", e)
            raise

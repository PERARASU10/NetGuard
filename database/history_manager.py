import sqlite3
import json
from typing import Optional, List
from database.db_manager import DBManager
from database.models import ConfigurationHistory, ActivityLogEntry
from utils.logger import get_logger

logger = get_logger("HistoryManager")

class HistoryManager:
    def __init__(self, db_manager: Optional[DBManager] = None):
        self.db_manager = db_manager or DBManager()

    def log_configuration_change(self, history: ConfigurationHistory) -> ConfigurationHistory:
        """Logs configuration change to history table."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO ConfigurationHistory (Timestamp, OldConfigJson, NewConfigJson, ChangeReason, ChangedBy, ResultStatus)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (
                history.timestamp, history.old_config_json, history.new_config_json,
                history.change_reason, history.changed_by, history.result_status
            ))
            history.id = cursor.lastrowid
            conn.commit()
            logger.info("Logged config change: Reason='%s', Result='%s'", history.change_reason, history.result_status)
            return history

    def get_configuration_history(self, limit: int = 50) -> List[ConfigurationHistory]:
        """Retrieves past configuration changes."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ConfigurationHistory ORDER BY ID DESC LIMIT ?;", (limit,))
            rows = cursor.fetchall()
            return [
                ConfigurationHistory(
                    id=row["ID"],
                    timestamp=row["Timestamp"],
                    old_config_json=row["OldConfigJson"],
                    new_config_json=row["NewConfigJson"],
                    change_reason=row["ChangeReason"],
                    changed_by=row["ChangedBy"],
                    result_status=row["ResultStatus"]
                )
                for row in rows
            ]

    def log_activity(self, entry: ActivityLogEntry) -> ActivityLogEntry:
        """Saves a structured audit log entry."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO ActivityLogs (Timestamp, Level, Component, Action, Details, Result)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (
                entry.timestamp, entry.level, entry.component,
                entry.action, entry.details, entry.result
            ))
            entry.id = cursor.lastrowid
            conn.commit()
            return entry

    def log_event(self, level: str, component: str, action: str, details: str = "", result: str = "Success") -> ActivityLogEntry:
        """Convenience method to log system activity."""
        entry = ActivityLogEntry(
            level=level, component=component, action=action, details=details, result=result
        )
        return self.log_activity(entry)

    def get_activity_logs(self, limit: int = 100, search_query: Optional[str] = None) -> List[ActivityLogEntry]:
        """Fetches recent activity logs with optional keyword search."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            if search_query:
                q = f"%{search_query}%"
                cursor.execute("""
                    SELECT * FROM ActivityLogs
                    WHERE Component LIKE ? OR Action LIKE ? OR Details LIKE ? OR Result LIKE ?
                    ORDER BY ID DESC LIMIT ?;
                """, (q, q, q, q, limit))
            else:
                cursor.execute("SELECT * FROM ActivityLogs ORDER BY ID DESC LIMIT ?;", (limit,))
            rows = cursor.fetchall()
            return [
                ActivityLogEntry(
                    id=row["ID"],
                    timestamp=row["Timestamp"],
                    level=row["Level"],
                    component=row["Component"],
                    action=row["Action"],
                    details=row["Details"],
                    result=row["Result"]
                )
                for row in rows
            ]

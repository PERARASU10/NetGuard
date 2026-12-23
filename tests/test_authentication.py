import unittest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch

from authentication.password_manager import PasswordManager
from service.service_auth import ServiceAuth
from database.db_manager import DBManager
from database.history_manager import HistoryManager

class TestAuthentication(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.auth_file = Path(self.temp_dir.name) / "config" / "auth.hash"
        self.db_path = Path(self.temp_dir.name) / "test_auth.db"

        self.db_mgr = DBManager(db_path=self.db_path)
        self.history_mgr = HistoryManager(db_manager=self.db_mgr)
        self.service_auth = ServiceAuth(history_manager=self.history_mgr)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_hashing_and_verification(self):
        self.auth_file.parent.mkdir(parents=True, exist_ok=True)
        with patch("authentication.password_manager.get_auth_hash_path", return_value=self.auth_file):
            pwd = "SecretCommonPassword123!"
            success = PasswordManager.set_common_password(pwd)
            self.assertTrue(success)
            self.assertTrue(PasswordManager.is_password_set())

            # Verify correct password
            self.assertTrue(PasswordManager.verify_password(pwd))

            # Verify wrong password
            self.assertFalse(PasswordManager.verify_password("WrongPassword!"))

    def test_service_auth_logging(self):
        self.auth_file.parent.mkdir(parents=True, exist_ok=True)
        with patch("authentication.password_manager.get_auth_hash_path", return_value=self.auth_file):
            pwd = "SecretCommonPassword123!"
            PasswordManager.set_common_password(pwd)

            # Valid auth
            auth_ok = self.service_auth.authenticate_request(pwd, action_name="TestReconfig")
            self.assertTrue(auth_ok)

            # Invalid auth
            auth_fail = self.service_auth.authenticate_request("WrongPwd", action_name="TestReconfig")
            self.assertFalse(auth_fail)

            logs = self.history_mgr.get_activity_logs()
            self.assertEqual(len(logs), 2)
            self.assertEqual(logs[0].result, "Denied")
            self.assertEqual(logs[1].result, "Success")

    def test_ipc_client_fallback(self):
        from authentication.ipc_client import IPCClient
        res = IPCClient.send_ipc_request({"action": "PING"})
        self.assertEqual(res.get("status"), "SUCCESS")
        self.assertEqual(res.get("message"), "PONG")

if __name__ == '__main__':
    unittest.main()

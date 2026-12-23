import unittest
import tempfile
from pathlib import Path
from database.db_manager import DBManager
from database.profile_manager import ProfileManager
from database.history_manager import HistoryManager
from database.models import UserRegistration, NetworkProfile, ConfigurationHistory, ActivityLogEntry

class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_netguard.db"
        self.db_mgr = DBManager(db_path=self.db_path)
        self.profile_mgr = ProfileManager(db_manager=self.db_mgr)
        self.history_mgr = HistoryManager(db_manager=self.db_mgr)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_user_registration_crud(self):
        user = UserRegistration(
            full_name="Arun Kumar",
            role="Data Entry Operator",
            department="Administration",
            computer_name="PC-01"
        )
        saved = self.profile_mgr.save_user_registration(user)
        self.assertIsNotNone(saved.id)

        fetched = self.profile_mgr.get_user_registration()
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.full_name, "Arun Kumar")
        self.assertEqual(fetched.computer_name, "PC-01")

    def test_network_profile_crud(self):
        profile = NetworkProfile(
            adapter_guid="{TEST-GUID-1234}",
            adapter_name="Ethernet",
            mac_address="00-15-5D-01-23-45",
            ip_mode="Static",
            ip_address="10.241.59.23",
            subnet_mask="255.255.255.0",
            gateway="10.241.59.1",
            primary_dns="8.8.8.8",
            proxy_enabled=True,
            proxy_address="172.31.11.110",
            proxy_port=8002
        )
        saved = self.profile_mgr.save_network_profile(profile)
        self.assertIsNotNone(saved.id)

        fetched = self.profile_mgr.get_registered_profile("{TEST-GUID-1234}")
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.ip_address, "10.241.59.23")
        self.assertTrue(fetched.proxy_enabled)
        self.assertEqual(fetched.proxy_port, 8002)

    def test_history_and_activity_logging(self):
        config_entry = ConfigurationHistory(
            old_config_json="{}",
            new_config_json='{"ip": "10.241.59.23"}',
            change_reason="Initial Setup",
            result_status="Success"
        )
        saved_hist = self.history_mgr.log_configuration_change(config_entry)
        self.assertIsNotNone(saved_hist.id)

        history_list = self.history_mgr.get_configuration_history()
        self.assertEqual(len(history_list), 1)
        self.assertEqual(history_list[0].change_reason, "Initial Setup")

        activity_entry = ActivityLogEntry(
            level="INFO",
            component="TestComp",
            action="StartupCheck",
            details="Checking status",
            result="Success"
        )
        saved_act = self.history_mgr.log_activity(activity_entry)
        self.assertIsNotNone(saved_act.id)

        logs = self.history_mgr.get_activity_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].action, "StartupCheck")

if __name__ == '__main__':
    unittest.main()

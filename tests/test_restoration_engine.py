import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from database.db_manager import DBManager
from database.profile_manager import ProfileManager
from database.history_manager import HistoryManager
from database.models import NetworkProfile
from service.restoration_engine import RestorationEngine

class TestRestorationEngine(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_engine.db"
        self.db_mgr = DBManager(db_path=self.db_path)
        self.profile_mgr = ProfileManager(db_manager=self.db_mgr)
        self.history_mgr = HistoryManager(db_manager=self.db_mgr)
        self.engine = RestorationEngine(profile_manager=self.profile_mgr, history_manager=self.history_mgr)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_mismatch_detection_match(self):
        reg = NetworkProfile(
            adapter_guid="{GUID-1}",
            adapter_name="Ethernet",
            mac_address="00-11-22-33-44-55",
            ip_mode="Static",
            ip_address="10.241.59.23",
            subnet_mask="255.255.255.0",
            gateway="10.241.59.1",
            primary_dns="8.8.8.8",
            proxy_enabled=True,
            proxy_address="172.31.11.110",
            proxy_port=8002
        )

        live_net = {
            "ip_mode": "Static",
            "ip_address": "10.241.59.23",
            "subnet_mask": "255.255.255.0",
            "gateway": "10.241.59.1",
            "primary_dns": "8.8.8.8"
        }

        live_proxy = {
            "proxy_enabled": True,
            "proxy_address": "172.31.11.110",
            "proxy_port": 8002
        }

        mismatches = self.engine._detect_mismatches(reg, live_net, live_proxy)
        self.assertEqual(len(mismatches), 0)

    def test_mismatch_detection_changes(self):
        reg = NetworkProfile(
            adapter_guid="{GUID-1}",
            adapter_name="Ethernet",
            mac_address="00-11-22-33-44-55",
            ip_mode="Static",
            ip_address="10.241.59.23",
            subnet_mask="255.255.255.0",
            gateway="10.241.59.1",
            primary_dns="8.8.8.8",
            proxy_enabled=True,
            proxy_address="172.31.11.110",
            proxy_port=8002
        )

        # User changed IP to 192.168.1.100 and disabled proxy
        live_net = {
            "ip_mode": "Static",
            "ip_address": "192.168.1.100",
            "subnet_mask": "255.255.255.0",
            "gateway": "192.168.1.1",
            "primary_dns": "8.8.8.8"
        }

        live_proxy = {
            "proxy_enabled": False,
            "proxy_address": None,
            "proxy_port": None
        }

        mismatches = self.engine._detect_mismatches(reg, live_net, live_proxy)
        self.assertGreater(len(mismatches), 0)
        self.assertTrue(any("IP Address" in m for m in mismatches))
        self.assertTrue(any("Proxy Enabled" in m for m in mismatches))

    @patch("service.restoration_engine.StartupManager.wait_for_adapter")
    @patch("service.restoration_engine.IPManager.apply_static_ip", return_value=(True, "OK"))
    @patch("service.restoration_engine.DNSManager.apply_static_dns", return_value=(True, "OK"))
    @patch("service.restoration_engine.ProxyManager.apply_proxy", return_value=(True, "OK"))
    def test_check_and_restore_trigger(self, mock_proxy, mock_dns, mock_ip, mock_adapter):
        # Save registered profile
        reg = NetworkProfile(
            adapter_guid="{GUID-1}",
            adapter_name="Ethernet",
            mac_address="00-11-22-33-44-55",
            ip_mode="Static",
            ip_address="10.241.59.23",
            subnet_mask="255.255.255.0",
            gateway="10.241.59.1",
            primary_dns="8.8.8.8",
            proxy_enabled=True,
            proxy_address="172.31.11.110",
            proxy_port=8002
        )
        self.profile_mgr.save_network_profile(reg)
        mock_adapter.return_value = {"guid": "{GUID-1}", "name": "Ethernet"}

        with patch("service.restoration_engine.AdapterManager.get_adapter_details") as mock_details, \
             patch("service.restoration_engine.ProxyManager.get_current_proxy") as mock_live_proxy:

            # Simulate initial mismatch
            mock_details.side_effect = [
                {"ip_mode": "Static", "ip_address": "192.168.1.100", "subnet_mask": "255.255.255.0", "gateway": "192.168.1.1"},
                # Post restoration matches
                {"ip_mode": "Static", "ip_address": "10.241.59.23", "subnet_mask": "255.255.255.0", "gateway": "10.241.59.1", "primary_dns": "8.8.8.8"}
            ]

            mock_live_proxy.side_effect = [
                {"proxy_enabled": False},
                # Post restoration matches
                {"proxy_enabled": True, "proxy_address": "172.31.11.110", "proxy_port": 8002}
            ]

            res = self.engine.check_and_restore(force_wait=False)
            self.assertEqual(res.get("status"), "Restored")
            mock_ip.assert_called_once()
            mock_proxy.assert_called_once()

if __name__ == '__main__':
    unittest.main()

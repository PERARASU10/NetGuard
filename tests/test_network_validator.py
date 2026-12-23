import unittest
from network.network_validator import (
    is_valid_ipv4,
    is_valid_subnet_mask,
    is_gateway_in_subnet,
    is_valid_port,
    validate_network_profile_dict
)

class TestNetworkValidator(unittest.TestCase):
    def test_ipv4_validation(self):
        self.assertTrue(is_valid_ipv4("10.241.59.23"))
        self.assertTrue(is_valid_ipv4("172.31.11.110"))
        self.assertTrue(is_valid_ipv4("8.8.8.8"))

        self.assertFalse(is_valid_ipv4("256.1.1.1"))
        self.assertFalse(is_valid_ipv4("10.241.59"))
        self.assertFalse(is_valid_ipv4("abc.def.ghi.jkl"))
        self.assertFalse(is_valid_ipv4(""))

    def test_subnet_mask_validation(self):
        self.assertTrue(is_valid_subnet_mask("255.255.255.0"))
        self.assertTrue(is_valid_subnet_mask("255.255.0.0"))
        self.assertTrue(is_valid_subnet_mask("255.0.0.0"))

        self.assertFalse(is_valid_subnet_mask("255.255.255.1"))
        self.assertFalse(is_valid_subnet_mask("255.255.255.255.0"))

    def test_gateway_in_subnet(self):
        self.assertTrue(is_gateway_in_subnet("10.241.59.23", "255.255.255.0", "10.241.59.1"))
        self.assertFalse(is_gateway_in_subnet("10.241.59.23", "255.255.255.0", "192.168.1.1"))

    def test_port_validation(self):
        self.assertTrue(is_valid_port(8002))
        self.assertTrue(is_valid_port("8002"))
        self.assertTrue(is_valid_port(80))

        self.assertFalse(is_valid_port(0))
        self.assertFalse(is_valid_port(70000))
        self.assertFalse(is_valid_port("invalid"))

    def test_validate_profile_dict(self):
        valid_profile = {
            "ip_mode": "Static",
            "ip_address": "10.241.59.23",
            "subnet_mask": "255.255.255.0",
            "gateway": "10.241.59.1",
            "primary_dns": "8.8.8.8",
            "proxy_enabled": True,
            "proxy_address": "172.31.11.110",
            "proxy_port": 8002
        }
        ok, errs = validate_network_profile_dict(valid_profile, check_conflict=False)
        self.assertTrue(ok)
        self.assertEqual(len(errs), 0)

        invalid_profile = {
            "ip_mode": "Static",
            "ip_address": "999.999.999.999",
            "subnet_mask": "255.255.255.0",
            "proxy_enabled": True,
            "proxy_address": "",
            "proxy_port": "abc"
        }
        ok, errs = validate_network_profile_dict(invalid_profile, check_conflict=False)
        self.assertFalse(ok)
        self.assertGreater(len(errs), 0)

if __name__ == '__main__':
    unittest.main()

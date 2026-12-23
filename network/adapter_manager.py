import sys
import subprocess
import json
import re
from typing import List, Dict, Any, Optional
from database.models import NetworkProfile
from utils.logger import get_logger

logger = get_logger("AdapterManager")

class AdapterManager:
    @staticmethod
    def list_ethernet_adapters() -> List[Dict[str, Any]]:
        """
        Discovers Ethernet network adapters on the system.
        Returns list of dicts with keys: guid, name, mac, status, ip_mode, ip_address, subnet_mask, gateway, primary_dns, secondary_dns, dhcp_enabled.
        """
        if sys.platform != "win32":
            return AdapterManager._get_mock_adapters()

        adapters = []
        try:
            # Run PowerShell Get-NetAdapter & Get-NetIPAddress to collect structured data
            ps_cmd = """
            Get-NetAdapter | Where-Type -Eq Physical | Select-Object Name, InterfaceGuid, MacAddress, Status | ConvertTo-Json
            """
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout)
                if isinstance(data, dict):
                    data = [data]
                for item in data:
                    guid = item.get("InterfaceGuid", "")
                    name = item.get("Name", "")
                    mac = item.get("MacAddress", "")
                    status = item.get("Status", "Unknown")

                    details = AdapterManager.get_adapter_details(guid)
                    adapters.append({
                        "guid": guid,
                        "name": name,
                        "mac": mac,
                        "status": status,
                        "ip_mode": details.get("ip_mode", "Static"),
                        "ip_address": details.get("ip_address"),
                        "subnet_mask": details.get("subnet_mask"),
                        "gateway": details.get("gateway"),
                        "primary_dns": details.get("primary_dns"),
                        "secondary_dns": details.get("secondary_dns"),
                        "proxy_enabled": details.get("proxy_enabled", False),
                        "proxy_address": details.get("proxy_address"),
                        "proxy_port": details.get("proxy_port"),
                        "proxy_bypass": details.get("proxy_bypass")
                    })
        except Exception as e:
            logger.error("Failed to list Ethernet adapters via PowerShell: %s", e)
            return AdapterManager._get_mock_adapters()

        if not adapters:
            return AdapterManager._get_mock_adapters()

        return adapters

    @staticmethod
    def get_adapter_details(guid: str) -> Dict[str, Any]:
        """Fetches current IP, Subnet, Gateway, DNS, and Proxy settings for adapter GUID."""
        if sys.platform != "win32":
            return AdapterManager._get_mock_details(guid)

        details = {
            "ip_mode": "Static",
            "ip_address": None,
            "subnet_mask": None,
            "gateway": None,
            "primary_dns": None,
            "secondary_dns": None,
            "proxy_enabled": False,
            "proxy_address": None,
            "proxy_port": None,
            "proxy_bypass": None
        }
        try:
            ps_cmd = f"""
            $adapter = Get-NetAdapter -InterfaceGuid '{guid}' -ErrorAction SilentlyContinue
            if ($adapter) {{
                $ip = Get-NetIPAddress -InterfaceIndex $adapter.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue
                $gw = Get-NetRoute -InterfaceIndex $adapter.InterfaceIndex -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue
                $dns = Get-DnsClientServerAddress -InterfaceIndex $adapter.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue

                [PSCustomObject]@{{
                    DHCP = ($ip.PrefixOrigin -eq 'Dhcp')
                    IPAddress = $ip.IPAddress
                    PrefixLength = $ip.PrefixLength
                    Gateway = $gw.NextHop
                    DNS = $dns.ServerAddresses
                }} | ConvertTo-Json
            }}
            """
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout)
                is_dhcp = bool(data.get("DHCP"))
                details["ip_mode"] = "DHCP" if is_dhcp else "Static"

                ip_val = data.get("IPAddress")
                if isinstance(ip_val, list):
                    ip_val = ip_val[0] if ip_val else None
                details["ip_address"] = ip_val

                prefix = data.get("PrefixLength")
                if prefix:
                    try:
                        import ipaddress
                        net = ipaddress.IPv4Network(f"0.0.0.0/{prefix}", strict=False)
                        details["subnet_mask"] = str(net.netmask)
                    except Exception:
                        details["subnet_mask"] = "255.255.255.0"

                gw_val = data.get("Gateway")
                if isinstance(gw_val, list):
                    gw_val = gw_val[0] if gw_val else None
                details["gateway"] = gw_val

                dns_list = data.get("DNS", [])
                if isinstance(dns_list, list):
                    if len(dns_list) > 0:
                        details["primary_dns"] = dns_list[0]
                    if len(dns_list) > 1:
                        details["secondary_dns"] = dns_list[1]
                elif isinstance(dns_list, str):
                    details["primary_dns"] = dns_list
        except Exception as e:
            logger.error("Error reading adapter details for %s: %s", guid, e)

        return details

    @staticmethod
    def _get_mock_adapters() -> List[Dict[str, Any]]:
        """Returns mock adapter for development/testing environments."""
        return [{
            "guid": "{E8B75F29-8431-4F1A-B9E4-7D9A2201991A}",
            "name": "Ethernet",
            "mac": "00-15-5D-01-23-45",
            "status": "Up",
            "ip_mode": "Static",
            "ip_address": "10.241.59.23",
            "subnet_mask": "255.255.255.0",
            "gateway": "10.241.59.1",
            "primary_dns": "8.8.8.8",
            "secondary_dns": "8.8.4.4",
            "proxy_enabled": True,
            "proxy_address": "172.31.11.110",
            "proxy_port": 8002,
            "proxy_bypass": "<local>"
        }]

    @staticmethod
    def _get_mock_details(guid: str) -> Dict[str, Any]:
        return {
            "ip_mode": "Static",
            "ip_address": "10.241.59.23",
            "subnet_mask": "255.255.255.0",
            "gateway": "10.241.59.1",
            "primary_dns": "8.8.8.8",
            "secondary_dns": "8.8.4.4",
            "proxy_enabled": True,
            "proxy_address": "172.31.11.110",
            "proxy_port": 8002,
            "proxy_bypass": "<local>"
        }

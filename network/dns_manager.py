import sys
import subprocess
from typing import Optional, Tuple
from utils.logger import get_logger

logger = get_logger("DNSManager")

class DNSManager:
    @staticmethod
    def _resolve_friendly_name(adapter_name_or_guid: str) -> str:
        if not adapter_name_or_guid:
            return "Ethernet"
        if adapter_name_or_guid.startswith("{") and adapter_name_or_guid.endswith("}"):
            from network.adapter_manager import AdapterManager
            adapters = AdapterManager.list_ethernet_adapters()
            for a in adapters:
                if a.get("guid", "").lower() == adapter_name_or_guid.lower():
                    return a.get("name", "Ethernet")
        return adapter_name_or_guid

    @staticmethod
    def apply_static_dns(adapter_name_or_guid: str, primary_dns: Optional[str], secondary_dns: Optional[str] = None) -> Tuple[bool, str]:
        """
        Applies static Primary and optional Secondary DNS servers to specified adapter.
        """
        if sys.platform != "win32":
            logger.info("Non-Windows OS: Mock applying Static DNS %s, %s", primary_dns, secondary_dns)
            return True, "Mock DNS applied successfully."

        friendly_name = DNSManager._resolve_friendly_name(adapter_name_or_guid)

        if not primary_dns or not primary_dns.strip():
            return DNSManager.reset_dhcp_dns(adapter_name_or_guid)

        dns_servers = [primary_dns.strip()]
        if secondary_dns and secondary_dns.strip():
            dns_servers.append(secondary_dns.strip())

        try:
            servers_str = ",".join([f"'{s}'" for s in dns_servers])
            ps_cmd = f"""
            $adapter = Get-NetAdapter | Where-Object {{ $_.InterfaceGuid -eq '{adapter_name_or_guid}' -or $_.Name -eq '{adapter_name_or_guid}' }}
            if (-not $adapter) {{ throw "Adapter not found: {adapter_name_or_guid}" }}

            Set-DnsClientServerAddress -InterfaceIndex $adapter.InterfaceIndex -ServerAddresses ({servers_str}) -ErrorAction Stop
            """
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0:
                logger.info("Applied DNS %s to adapter %s", dns_servers, adapter_name_or_guid)
                return True, "DNS servers configured successfully."
            else:
                # Fallback to netsh
                return DNSManager._apply_dns_netsh(adapter_name_or_guid, primary_dns, secondary_dns)
        except Exception as e:
            logger.error("Exception applying DNS: %s", e)
            return False, str(e)

    @staticmethod
    def _apply_dns_netsh(adapter_name: str, primary_dns: str, secondary_dns: Optional[str]) -> Tuple[bool, str]:
        try:
            cmd1 = f'netsh interface ip set dns name="{adapter_name}" static {primary_dns.strip()} primary'
            subprocess.run(cmd1, shell=True, capture_output=True, text=True)
            if secondary_dns and secondary_dns.strip():
                cmd2 = f'netsh interface ip add dns name="{adapter_name}" {secondary_dns.strip()} index=2'
                subprocess.run(cmd2, shell=True, capture_output=True, text=True)
            return True, "DNS servers applied via netsh."
        except Exception as e:
            return False, str(e)

    @staticmethod
    def reset_dhcp_dns(adapter_name_or_guid: str) -> Tuple[bool, str]:
        """Resets DNS configuration to DHCP (automatic) mode."""
        if sys.platform != "win32":
            logger.info("Non-Windows OS: Mock resetting DNS to DHCP")
            return True, "Mock DNS reset to DHCP."

        try:
            ps_cmd = f"""
            $adapter = Get-NetAdapter | Where-Object {{ $_.InterfaceGuid -eq '{adapter_name_or_guid}' -or $_.Name -eq '{adapter_name_or_guid}' }}
            if (-not $adapter) {{ throw "Adapter not found: {adapter_name_or_guid}" }}

            Set-DnsClientServerAddress -InterfaceIndex $adapter.InterfaceIndex -ResetServerAddresses -ErrorAction Stop
            """
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0:
                logger.info("Reset DNS to DHCP for adapter %s", adapter_name_or_guid)
                return True, "DNS reset to DHCP successfully."
            else:
                cmd = f'netsh interface ip set dns name="{adapter_name_or_guid}" source=dhcp'
                res_netsh = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                return res_netsh.returncode == 0, res_netsh.stderr.strip()
        except Exception as e:
            logger.error("Exception resetting DNS to DHCP: %s", e)
            return False, str(e)

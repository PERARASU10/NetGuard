import sys
import subprocess
import ipaddress
from typing import Optional, Tuple
from utils.logger import get_logger

logger = get_logger("IPManager")

class IPManager:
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
    def apply_static_ip(adapter_name_or_guid: str, ip: str, subnet_mask: str, gateway: Optional[str] = None) -> Tuple[bool, str]:
        """
        Applies a static IPv4 address, subnet mask, and default gateway to the specified adapter.
        """
        if sys.platform != "win32":
            logger.info("Non-Windows OS: Mock applying Static IP %s / %s / %s", ip, subnet_mask, gateway)
            return True, "Mock Static IP applied successfully."

        friendly_name = IPManager._resolve_friendly_name(adapter_name_or_guid)

        try:
            # Convert subnet mask to prefix length
            net = ipaddress.IPv4Network(f"0.0.0.0/{subnet_mask.strip()}", strict=False)
            prefix_len = net.prefixlen

            ps_cmd = f"""
            $adapter = Get-NetAdapter | Where-Object {{ $_.InterfaceGuid -eq '{adapter_name_or_guid}' -or $_.Name -eq '{friendly_name}' }}
            if (-not $adapter) {{ throw "Adapter not found: {friendly_name}" }}

            # Disable DHCP for IP
            Set-NetIPInterface -InterfaceIndex $adapter.InterfaceIndex -Dhcp Disabled -ErrorAction SilentlyContinue

            $existing = Get-NetIPAddress -InterfaceIndex $adapter.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue
            if ($existing) {{
                # Remove existing IP addresses
                $existing | Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue
            }}

            # Remove existing default gateway routes
            Remove-NetRoute -InterfaceIndex $adapter.InterfaceIndex -DestinationPrefix '0.0.0.0/0' -Confirm:$false -ErrorAction SilentlyContinue

            # Create new IP address
            New-NetIPAddress -InterfaceIndex $adapter.InterfaceIndex -IPAddress '{ip.strip()}' -PrefixLength {prefix_len} -ErrorAction Stop
            """

            if gateway and gateway.strip():
                ps_cmd += f"""
                New-NetRoute -InterfaceIndex $adapter.InterfaceIndex -DestinationPrefix '0.0.0.0/0' -NextHop '{gateway.strip()}' -ErrorAction Stop
                """

            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0:
                logger.info("Applied Static IP %s/%s GW: %s to %s", ip, subnet_mask, gateway, friendly_name)
                return True, "Static IP applied successfully."
            else:
                logger.warning("PowerShell static IP failed (%s); trying netsh fallback...", res.stderr.strip())
                # Fallback to netsh
                return IPManager._apply_static_netsh(friendly_name, ip, subnet_mask, gateway)
        except Exception as e:
            logger.error("Exception applying static IP: %s", e)
            return IPManager._apply_static_netsh(friendly_name, ip, subnet_mask, gateway)

    @staticmethod
    def _apply_static_netsh(adapter_name: str, ip: str, subnet_mask: str, gateway: Optional[str]) -> Tuple[bool, str]:
        try:
            gw_str = f"gateway={gateway.strip()} gwmetric=1" if (gateway and gateway.strip()) else ""
            cmd = f'netsh interface ip set address name="{adapter_name}" static {ip.strip()} {subnet_mask.strip()} {gw_str}'
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if res.returncode == 0:
                return True, "Static IP applied via netsh."
            err = (res.stderr or res.stdout or "").strip() or "Access denied (Administrator privileges required)."
            return False, err
        except Exception as e:
            return False, str(e)

    @staticmethod
    def apply_dhcp_ip(adapter_name_or_guid: str) -> Tuple[bool, str]:
        """
        Enables DHCP mode for IPv4 address on the specified adapter.
        """
        if sys.platform != "win32":
            logger.info("Non-Windows OS: Mock applying DHCP IP")
            return True, "Mock DHCP IP applied successfully."

        friendly_name = IPManager._resolve_friendly_name(adapter_name_or_guid)

        try:
            ps_cmd = f"""
            $adapter = Get-NetAdapter | Where-Object {{ $_.InterfaceGuid -eq '{adapter_name_or_guid}' -or $_.Name -eq '{friendly_name}' }}
            if (-not $adapter) {{ throw "Adapter not found: {friendly_name}" }}

            Set-NetIPInterface -InterfaceIndex $adapter.InterfaceIndex -Dhcp Enabled -ErrorAction Stop
            Remove-NetRoute -InterfaceIndex $adapter.InterfaceIndex -DestinationPrefix '0.0.0.0/0' -Confirm:$false -ErrorAction SilentlyContinue
            """
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
            if res.returncode == 0:
                logger.info("Enabled DHCP IP for adapter %s", friendly_name)
                return True, "DHCP enabled successfully."
            else:
                # Fallback to netsh
                cmd = f'netsh interface ip set address name="{friendly_name}" source=dhcp'
                res_netsh = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if res_netsh.returncode == 0:
                    return True, "DHCP enabled via netsh."
                err = (res_netsh.stderr or res_netsh.stdout or "").strip() or "Access denied (Administrator privileges required)."
                return False, err
        except Exception as e:
            logger.error("Exception enabling DHCP IP: %s", e)
            return False, str(e)

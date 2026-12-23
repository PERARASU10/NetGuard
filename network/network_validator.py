import ipaddress
import subprocess
import sys
from typing import Tuple, List, Optional
from utils.logger import get_logger

logger = get_logger("NetworkValidator")

VALID_SUBNET_MASKS = {
    "255.255.255.255", "255.255.255.254", "255.255.255.252", "255.255.255.248",
    "255.255.255.240", "255.255.255.224", "255.255.255.192", "255.255.255.128",
    "255.255.255.0",   "255.255.254.0",   "255.255.252.0",   "255.255.248.0",
    "255.255.240.0",   "255.255.224.0",   "255.255.192.0",   "255.255.128.0",
    "255.255.0.0",     "255.254.0.0",     "255.252.0.0",     "255.248.0.0",
    "255.240.0.0",     "255.224.0.0",     "255.192.0.0",     "255.128.0.0",
    "255.0.0.0",       "254.0.0.0",       "252.0.0.0",       "248.0.0.0",
    "240.0.0.0",       "224.0.0.0",       "192.0.0.0",       "128.0.0.0"
}

def is_valid_ipv4(ip: Optional[str]) -> bool:
    """Checks whether string is a valid IPv4 address."""
    if not ip or not isinstance(ip, str):
        return False
    try:
        obj = ipaddress.IPv4Address(ip.strip())
        return not (obj.is_multicast or obj.is_unspecified)
    except ValueError:
        return False

def is_valid_subnet_mask(mask: Optional[str]) -> bool:
    """Checks whether string is a valid IPv4 subnet mask."""
    if not mask or not isinstance(mask, str):
        return False
    mask = mask.strip()
    return mask in VALID_SUBNET_MASKS

def is_gateway_in_subnet(ip: str, mask: str, gateway: str) -> bool:
    """Verifies whether default gateway is within the IP address's subnet."""
    if not (is_valid_ipv4(ip) and is_valid_subnet_mask(mask) and is_valid_ipv4(gateway)):
        return False
    try:
        network = ipaddress.IPv4Network(f"{ip.strip()}/{mask.strip()}", strict=False)
        gw_ip = ipaddress.IPv4Address(gateway.strip())
        return gw_ip in network
    except ValueError:
        return False

def is_valid_port(port: Optional[int]) -> bool:
    """Checks whether port is an integer between 1 and 65535."""
    if port is None:
        return False
    try:
        p = int(port)
        return 1 <= p <= 65535
    except (ValueError, TypeError):
        return False

def is_ip_conflicting(ip: str, timeout_ms: int = 1000) -> bool:
    """
    Attempts to ping target IP to detect if another computer is actively using it.
    Returns True if target responds to ICMP echo request (indicating conflict).
    """
    if not is_valid_ipv4(ip):
        return False
    try:
        if sys.platform == "win32":
            cmd = ["ping", "-n", "1", "-w", str(timeout_ms), ip.strip()]
        else:
            cmd = ["ping", "-c", "1", "-W", str(max(1, timeout_ms // 1000)), ip.strip()]

        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0
    except Exception as e:
        logger.warning("Error during IP conflict check for %s: %s", ip, e)
        return False

def validate_network_profile_dict(profile_data: dict, check_conflict: bool = False) -> Tuple[bool, List[str]]:
    """
    Validates a complete network profile dictionary.
    Returns (is_valid, list_of_error_strings).
    """
    errors: List[str] = []
    ip_mode = profile_data.get("ip_mode", "Static")

    if ip_mode not in ("Static", "DHCP"):
        errors.append("Invalid IP mode. Must be 'Static' or 'DHCP'.")

    if ip_mode == "Static":
        ip = profile_data.get("ip_address")
        subnet = profile_data.get("subnet_mask")
        gateway = profile_data.get("gateway")
        primary_dns = profile_data.get("primary_dns")
        secondary_dns = profile_data.get("secondary_dns")

        if not is_valid_ipv4(ip):
            errors.append(f"Invalid IPv4 address: '{ip}'.")
        if not is_valid_subnet_mask(subnet):
            errors.append(f"Invalid Subnet Mask: '{subnet}'.")

        if gateway:
            if not is_valid_ipv4(gateway):
                errors.append(f"Invalid Default Gateway IP: '{gateway}'.")
            elif ip and subnet and is_valid_ipv4(ip) and is_valid_subnet_mask(subnet):
                if not is_gateway_in_subnet(ip, subnet, gateway):
                    errors.append(f"Gateway '{gateway}' is outside subnet range for IP '{ip}' and Mask '{subnet}'.")

        if primary_dns and not is_valid_ipv4(primary_dns):
            errors.append(f"Invalid Primary DNS IP: '{primary_dns}'.")
        if secondary_dns and not is_valid_ipv4(secondary_dns):
            errors.append(f"Invalid Secondary DNS IP: '{secondary_dns}'.")

        if check_conflict and ip and is_valid_ipv4(ip):
            if is_ip_conflicting(ip):
                errors.append(f"IP Conflict Detected: '{ip}' is already in use by another device on the network.")

    # Proxy Validation
    if profile_data.get("proxy_enabled"):
        proxy_addr = profile_data.get("proxy_address")
        proxy_port = profile_data.get("proxy_port")

        if not proxy_addr or not proxy_addr.strip():
            errors.append("Proxy address cannot be empty when proxy is enabled.")
        if not is_valid_port(proxy_port):
            errors.append(f"Invalid Proxy Port: '{proxy_port}'. Must be 1 - 65535.")

    return len(errors) == 0, errors

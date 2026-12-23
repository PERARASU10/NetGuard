import sys
import subprocess
import ctypes
from typing import Optional, Tuple, Dict, Any
from utils.logger import get_logger

logger = get_logger("ProxyManager")

if sys.platform == "win32":
    import winreg

INTERNET_OPTION_SETTINGS_CHANGED = 39
INTERNET_OPTION_REFRESH = 37

class ProxyManager:
    @staticmethod
    def get_current_proxy() -> Dict[str, Any]:
        """Reads current WinINET & WinHTTP proxy configuration."""
        result = {
            "proxy_enabled": False,
            "proxy_address": None,
            "proxy_port": None,
            "proxy_bypass": None
        }

        if sys.platform != "win32":
            return result

        try:
            # Read WinINET HKCU
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
                enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
                result["proxy_enabled"] = bool(enabled)

                try:
                    server, _ = winreg.QueryValueEx(key, "ProxyServer")
                    if server:
                        if ":" in server:
                            parts = server.rsplit(":", 1)
                            result["proxy_address"] = parts[0].replace("http=", "")
                            result["proxy_port"] = int(parts[1])
                        else:
                            result["proxy_address"] = server
                except FileNotFoundError:
                    pass

                try:
                    bypass, _ = winreg.QueryValueEx(key, "ProxyOverride")
                    result["proxy_bypass"] = bypass
                except FileNotFoundError:
                    pass
        except Exception as e:
            logger.error("Error reading proxy settings from registry: %s", e)

        return result

    @staticmethod
    def apply_proxy(enabled: bool, address: Optional[str] = None, port: Optional[int] = None, bypass: Optional[str] = None) -> Tuple[bool, str]:
        """
        Applies proxy settings across both WinINET (Registry) and WinHTTP (System) layers.
        """
        if sys.platform != "win32":
            logger.info("Non-Windows OS: Mock applying Proxy (enabled=%s, addr=%s, port=%s)", enabled, address, port)
            return True, "Mock proxy applied successfully."

        wininet_ok, wininet_msg = ProxyManager._apply_wininet_proxy(enabled, address, port, bypass)
        winhttp_ok, winhttp_msg = ProxyManager._apply_winhttp_proxy(enabled, address, port, bypass)

        if wininet_ok:
            if not winhttp_ok:
                logger.warning("WinINET proxy configured successfully; WinHTTP update requires administrator elevation (%s)", winhttp_msg)
            else:
                logger.info("Proxy applied successfully across WinINET & WinHTTP (Enabled=%s, Server=%s:%s)", enabled, address, port)
            return True, "Proxy configured successfully."
        else:
            errMsg = f"WinINET: {wininet_msg}; WinHTTP: {winhttp_msg}"
            logger.error("Proxy configuration incomplete: %s", errMsg)
            return False, errMsg
            return False, errMsg

    @staticmethod
    def _apply_wininet_proxy(enabled: bool, address: Optional[str], port: Optional[int], bypass: Optional[str]) -> Tuple[bool, str]:
        try:
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"

            # Prepare proxy server string
            server_str = f"{address.strip()}:{port}" if (enabled and address and port) else ""
            bypass_str = bypass.strip() if (enabled and bypass) else "<local>"

            # Update HKCU
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
                winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enabled else 0)
                if server_str:
                    winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, server_str)
                if bypass_str:
                    winreg.SetValueEx(key, "ProxyOverride", 0, winreg.REG_SZ, bypass_str)

            # Update HKLM if running elevated
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_WRITE) as key_lm:
                    winreg.SetValueEx(key_lm, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enabled else 0)
                    if server_str:
                        winreg.SetValueEx(key_lm, "ProxyServer", 0, winreg.REG_SZ, server_str)
                    if bypass_str:
                        winreg.SetValueEx(key_lm, "ProxyOverride", 0, winreg.REG_SZ, bypass_str)
            except Exception:
                pass  # Standard user might not write HKLM, but HKCU succeeds

            # Notify WinINET system to apply changes immediately
            ProxyManager.refresh_wininet_settings()
            return True, "WinINET proxy updated."
        except Exception as e:
            return False, f"WinINET error: {e}"

    @staticmethod
    def _apply_winhttp_proxy(enabled: bool, address: Optional[str], port: Optional[int], bypass: Optional[str]) -> Tuple[bool, str]:
        try:
            if enabled and address and port:
                server_str = f"http={address.strip()}:{port}"
                bypass_str = f'"{bypass.strip()}"' if bypass else '"<local>"'
                cmd = f'netsh winhttp set proxy proxy-server="{server_str}" bypass-list={bypass_str}'
            else:
                cmd = 'netsh winhttp reset proxy'

            res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if res.returncode == 0:
                return True, "WinHTTP proxy updated."
            else:
                return False, res.stderr.strip() or "netsh winhttp failed"
        except Exception as e:
            return False, f"WinHTTP exception: {e}"

    @staticmethod
    def refresh_wininet_settings() -> None:
        """Invokes WinINET API InternetSetOption to force immediate settings reload."""
        if sys.platform == "win32":
            try:
                wininet = ctypes.windll.wininet
                wininet.InternetSetOptionW(0, INTERNET_OPTION_SETTINGS_CHANGED, 0, 0)
                wininet.InternetSetOptionW(0, INTERNET_OPTION_REFRESH, 0, 0)
            except Exception as e:
                logger.warning("Failed to invoke InternetSetOption: %s", e)

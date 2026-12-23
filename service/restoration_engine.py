import json
from typing import Dict, Any, Tuple, Optional
from database.profile_manager import ProfileManager
from database.history_manager import HistoryManager
from database.models import NetworkProfile, ConfigurationHistory, ActivityLogEntry
from network.adapter_manager import AdapterManager
from network.ip_manager import IPManager
from network.dns_manager import DNSManager
from network.proxy_manager import ProxyManager
from service.startup_manager import StartupManager
from utils.logger import get_logger

logger = get_logger("RestorationEngine")

class RestorationEngine:
    def __init__(self, profile_manager: Optional[ProfileManager] = None, history_manager: Optional[HistoryManager] = None):
        self.profile_manager = profile_manager or ProfileManager()
        self.history_manager = history_manager or HistoryManager()

    def get_status_summary(self) -> Dict[str, Any]:
        reg_profile = self.profile_manager.get_registered_profile()
        if not reg_profile:
            return {"status": "Not Registered", "message": "No registered network profile."}
        return {"status": "Registered", "profile": reg_profile.to_dict()}

    def check_status(self) -> Dict[str, Any]:
        """
        Read-only status check comparing live settings against registered profile.
        Does NOT apply restoration. Fast and safe for GUI status polling.
        """
        reg_profile = self.profile_manager.get_registered_profile()
        if not reg_profile:
            return {"status": "Not Registered", "message": "No registered network profile found."}

        adapters = AdapterManager.list_ethernet_adapters()
        adapter_info = next((a for a in adapters if a.get("guid", "").lower() == reg_profile.adapter_guid.lower()), None)
        if not adapter_info and adapters:
            adapter_info = adapters[0]

        if not adapter_info:
            return {"status": "Adapter Not Found", "message": f"Adapter '{reg_profile.adapter_name}' not detected."}

        live_details = AdapterManager.get_adapter_details(adapter_info.get("guid", reg_profile.adapter_guid))
        live_proxy = ProxyManager.get_current_proxy()

        mismatches = self._detect_mismatches(reg_profile, live_details, live_proxy)
        if not mismatches:
            return {
                "status": "Match",
                "message": "All network settings match registered profile.",
                "registered_profile": reg_profile.to_dict(),
                "live_profile": live_details,
                "mismatches": []
            }
        else:
            return {
                "status": "Changed",
                "message": f"Mismatches detected: {'; '.join(mismatches)}",
                "registered_profile": reg_profile.to_dict(),
                "live_profile": live_details,
                "mismatches": mismatches
            }

    def check_and_restore(self, force_wait: bool = True) -> Dict[str, Any]:
        """
        Executes startup mismatch detection and automatic profile restoration.
        """
        logger.info("RestorationEngine: Starting network configuration verification check...")

        reg_profile = self.profile_manager.get_registered_profile()
        if not reg_profile:
            msg = "No registered network profile found in local database."
            logger.warning("RestorationEngine: %s", msg)
            self.history_manager.log_event("WARNING", "RestorationEngine", "StartupCheck", msg, "Not Registered")
            return {"status": "Not Registered", "message": msg}

        # Wait for adapter readiness if needed
        adapter_info = StartupManager.wait_for_adapter(target_guid=reg_profile.adapter_guid, max_wait_sec=30 if force_wait else 2)
        if not adapter_info:
            # Fallback check any ethernet adapter
            adapters = AdapterManager.list_ethernet_adapters()
            adapter_info = adapters[0] if adapters else None

        if not adapter_info:
            msg = f"Registered Ethernet adapter ({reg_profile.adapter_name}) not detected on system."
            logger.error("RestorationEngine: %s", msg)
            self.history_manager.log_event("ERROR", "RestorationEngine", "StartupCheck", msg, "Adapter Not Found")
            return {"status": "Failed", "message": msg}

        # Fetch live settings
        live_details = AdapterManager.get_adapter_details(adapter_info.get("guid", reg_profile.adapter_guid))
        live_proxy = ProxyManager.get_current_proxy()

        # Compare settings
        mismatches = self._detect_mismatches(reg_profile, live_details, live_proxy)

        if not mismatches:
            msg = "All network & proxy settings match registered profile."
            logger.info("RestorationEngine: %s", msg)
            self.history_manager.log_event("INFO", "RestorationEngine", "StartupCheck", msg, "Match")
            return {
                "status": "Match",
                "message": msg,
                "registered_profile": reg_profile.to_dict(),
                "live_profile": live_details,
                "mismatches": []
            }

        # Mismatch detected -> Log mismatch event
        mismatch_summary = "; ".join(mismatches)
        logger.warning("RestorationEngine: Mismatches detected: %s", mismatch_summary)
        self.history_manager.log_event("WARNING", "RestorationEngine", "MismatchDetected", mismatch_summary, "Detected")

        # Perform Restoration
        restore_success, restore_logs = self._apply_restoration(reg_profile, adapter_info.get("name", reg_profile.adapter_name))

        if restore_success:
            # Verify restoration
            post_details = AdapterManager.get_adapter_details(adapter_info.get("guid", reg_profile.adapter_guid))
            post_proxy = ProxyManager.get_current_proxy()
            post_mismatches = self._detect_mismatches(reg_profile, post_details, post_proxy)

            if not post_mismatches:
                msg = f"Network profile successfully restored. ({mismatch_summary})"
                logger.info("RestorationEngine: %s", msg)
                self.history_manager.log_event("INFO", "RestorationEngine", "Restoration", msg, "Success")

                # Record config history
                self.history_manager.log_configuration_change(ConfigurationHistory(
                    old_config_json=json.dumps(live_details),
                    new_config_json=json.dumps(reg_profile.to_dict()),
                    change_reason=f"Automatic Startup Restoration ({mismatch_summary})",
                    changed_by="NetGuard Service",
                    result_status="Success"
                ))

                return {
                    "status": "Restored",
                    "message": msg,
                    "registered_profile": reg_profile.to_dict(),
                    "mismatches": mismatches
                }
            else:
                msg = f"Restoration attempted but verification failed for: {'; '.join(post_mismatches)}"
                logger.error("RestorationEngine: %s", msg)
                self.history_manager.log_event("ERROR", "RestorationEngine", "RestorationVerification", msg, "Failed")
                return {
                    "status": "Failed",
                    "message": msg,
                    "registered_profile": reg_profile.to_dict(),
                    "mismatches": post_mismatches
                }
        else:
            msg = f"Failed to restore registered profile: {'; '.join(restore_logs)}"
            logger.error("RestorationEngine: %s", msg)
            self.history_manager.log_event("ERROR", "RestorationEngine", "Restoration", msg, "Failed")
            return {
                "status": "Failed",
                "message": msg,
                "registered_profile": reg_profile.to_dict(),
                "mismatches": mismatches
            }

    def _detect_mismatches(self, reg: NetworkProfile, live_net: Dict[str, Any], live_proxy: Dict[str, Any]) -> list[str]:
        mismatches = []

        # IP Mode mismatch
        if reg.ip_mode != live_net.get("ip_mode"):
            mismatches.append(f"IP Mode (Registered: {reg.ip_mode}, Live: {live_net.get('ip_mode')})")

        if reg.ip_mode == "Static":
            if reg.ip_address and reg.ip_address != live_net.get("ip_address"):
                mismatches.append(f"IP Address (Registered: {reg.ip_address}, Live: {live_net.get('ip_address')})")
            if reg.subnet_mask and reg.subnet_mask != live_net.get("subnet_mask"):
                mismatches.append(f"Subnet Mask (Registered: {reg.subnet_mask}, Live: {live_net.get('subnet_mask')})")
            if reg.gateway and reg.gateway != live_net.get("gateway"):
                mismatches.append(f"Gateway (Registered: {reg.gateway}, Live: {live_net.get('gateway')})")
            if reg.primary_dns and reg.primary_dns != live_net.get("primary_dns"):
                mismatches.append(f"Primary DNS (Registered: {reg.primary_dns}, Live: {live_net.get('primary_dns')})")

        # Proxy mismatch
        if reg.proxy_enabled != live_proxy.get("proxy_enabled"):
            mismatches.append(f"Proxy Enabled (Registered: {reg.proxy_enabled}, Live: {live_proxy.get('proxy_enabled')})")
        elif reg.proxy_enabled:
            if reg.proxy_address and reg.proxy_address != live_proxy.get("proxy_address"):
                mismatches.append(f"Proxy Address (Registered: {reg.proxy_address}, Live: {live_proxy.get('proxy_address')})")
            if reg.proxy_port and reg.proxy_port != live_proxy.get("proxy_port"):
                mismatches.append(f"Proxy Port (Registered: {reg.proxy_port}, Live: {live_proxy.get('proxy_port')})")

        return mismatches

    def _apply_restoration(self, reg: NetworkProfile, adapter_name: str) -> Tuple[bool, list[str]]:
        logs = []
        overall_success = True

        # Restore IP
        if reg.ip_mode == "Static":
            ok, msg = IPManager.apply_static_ip(adapter_name, reg.ip_address, reg.subnet_mask, reg.gateway)
            logs.append(f"Static IP: {msg}")
            if not ok:
                overall_success = False

            # Restore DNS
            if reg.primary_dns:
                ok_dns, msg_dns = DNSManager.apply_static_dns(adapter_name, reg.primary_dns, reg.secondary_dns)
                logs.append(f"DNS: {msg_dns}")
                if not ok_dns:
                    overall_success = False
        else:
            ok, msg = IPManager.apply_dhcp_ip(adapter_name)
            DNSManager.reset_dhcp_dns(adapter_name)
            logs.append(f"DHCP IP: {msg}")
            if not ok:
                overall_success = False

        # Restore Proxy
        ok_p, msg_p = ProxyManager.apply_proxy(
            enabled=reg.proxy_enabled,
            address=reg.proxy_address,
            port=reg.proxy_port,
            bypass=reg.proxy_bypass
        )
        logs.append(f"Proxy: {msg_p}")
        if not ok_p:
            overall_success = False

        return overall_success, logs

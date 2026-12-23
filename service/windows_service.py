import sys
import time
import json
from typing import Dict, Any, Optional

from utils.logger import get_logger
from utils.system_utils import ensure_directories, apply_folder_permissions
from database.profile_manager import ProfileManager
from database.history_manager import HistoryManager
from database.models import UserRegistration, NetworkProfile, ConfigurationHistory
from authentication.password_manager import PasswordManager
from service.service_auth import ServiceAuth
from service.restoration_engine import RestorationEngine
from service.ipc_server import IPCServer
from network.network_validator import validate_network_profile_dict

logger = get_logger("WindowsService")

try:
    import win32serviceutil
    import win32service
    import win32event
    import servicemanager
    WIN32_SERVICE_AVAILABLE = True
except ImportError:
    WIN32_SERVICE_AVAILABLE = False

class NetGuardServiceManager:
    """Core logic runner for NetGuard Windows Service."""
    def __init__(self):
        ensure_directories()
        apply_folder_permissions()

        self.profile_mgr = ProfileManager()
        self.history_mgr = HistoryManager()
        self.auth_mgr = ServiceAuth(self.history_mgr)
        self.engine = RestorationEngine(self.profile_mgr, self.history_mgr)
        self.ipc_server = IPCServer(self.handle_ipc_command)

    def start(self):
        logger.info("NetGuard Service initializing...")
        self.ipc_server.start()

        # Run startup network verification check
        try:
            res = self.engine.check_and_restore(force_wait=True)
            logger.info("Startup restoration check result: %s", res.get("status"))
        except Exception as e:
            logger.error("Error during startup restoration check: %s", e)

    def stop(self):
        logger.info("NetGuard Service shutting down...")
        self.ipc_server.stop()

    def handle_ipc_command(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatches IPC requests received from GUI over Named Pipe."""
        action = req.get("action")
        logger.info("IPC Command received: %s", action)

        if action == "PING":
            return {"status": "SUCCESS", "message": "PONG"}

        elif action == "GET_STATUS":
            res = self.engine.check_status()
            user = self.profile_mgr.get_user_registration()
            profile = self.profile_mgr.get_registered_profile()
            return {
                "status": "SUCCESS",
                "protection_status": res.get("status", "Unknown"),
                "message": res.get("message", ""),
                "user": user.to_dict() if user else None,
                "profile": profile.to_dict() if profile else None,
                "mismatches": res.get("mismatches", [])
            }

        elif action == "TRIGGER_CHECK":
            res = self.engine.check_and_restore(force_wait=False)
            return {"status": "SUCCESS", "result": res}

        elif action == "RECONFIGURE":
            password = req.get("password", "")
            if not self.auth_mgr.authenticate_request(password, action_name="Reconfiguration"):
                return {"status": "DENIED", "message": "Invalid password."}

            new_profile_dict = req.get("new_profile", {})
            user_details = req.get("user_details")

            # Validate input
            valid, errs = validate_network_profile_dict(new_profile_dict, check_conflict=True)
            if not valid:
                err_msg = "; ".join(errs)
                logger.warning("Reconfigure validation failed: %s", err_msg)
                return {"status": "ERROR", "message": err_msg}

            # Backup old profile
            old_profile = self.profile_mgr.get_registered_profile()
            old_json = json.dumps(old_profile.to_dict()) if old_profile else "{}"

            # Create new profile object
            new_profile = NetworkProfile(
                adapter_guid=new_profile_dict.get("adapter_guid", old_profile.adapter_guid if old_profile else ""),
                adapter_name=new_profile_dict.get("adapter_name", old_profile.adapter_name if old_profile else "Ethernet"),
                mac_address=new_profile_dict.get("mac_address", old_profile.mac_address if old_profile else ""),
                ip_mode=new_profile_dict.get("ip_mode", "Static"),
                ip_address=new_profile_dict.get("ip_address"),
                subnet_mask=new_profile_dict.get("subnet_mask"),
                gateway=new_profile_dict.get("gateway"),
                primary_dns=new_profile_dict.get("primary_dns"),
                secondary_dns=new_profile_dict.get("secondary_dns"),
                proxy_enabled=bool(new_profile_dict.get("proxy_enabled")),
                proxy_address=new_profile_dict.get("proxy_address"),
                proxy_port=int(new_profile_dict.get("proxy_port")) if new_profile_dict.get("proxy_port") else None,
                proxy_bypass=new_profile_dict.get("proxy_bypass")
            )

            # Apply new profile settings to network
            ok, apply_logs = self.engine._apply_restoration(new_profile, new_profile.adapter_name)

            if ok:
                # Save profile to DB
                self.profile_mgr.save_network_profile(new_profile)

                if user_details:
                    user_obj = UserRegistration(
                        full_name=user_details.get("full_name", ""),
                        role=user_details.get("role", ""),
                        department=user_details.get("department", ""),
                        computer_name=user_details.get("computer_name", "")
                    )
                    self.profile_mgr.save_user_registration(user_obj)

                # Log config history
                self.history_mgr.log_configuration_change(ConfigurationHistory(
                    old_config_json=old_json,
                    new_config_json=json.dumps(new_profile.to_dict()),
                    change_reason="Authorised Reconfiguration",
                    changed_by="Administrator (via Reconfigure)",
                    result_status="Success"
                ))

                self.history_mgr.log_event("INFO", "Service", "Reconfiguration", "Authorised reconfiguration successfully applied.", "Success")
                return {"status": "SUCCESS", "message": "Configuration updated successfully."}
            else:
                # Rollback if failed
                if old_profile:
                    logger.warning("Reconfiguration failed; rolling back to previous profile...")
                    self.engine._apply_restoration(old_profile, old_profile.adapter_name)

                err_msg = f"Failed to apply reconfiguration: {'; '.join(apply_logs)}"
                self.history_mgr.log_event("ERROR", "Service", "Reconfiguration", err_msg, "Rollback")
                return {"status": "ERROR", "message": err_msg}

        elif action == "INITIAL_REGISTER":
            user_data = req.get("user_details", {})
            profile_data = req.get("network_profile", {})
            password = req.get("password", "")

            if not user_data or not profile_data or not password:
                return {"status": "ERROR", "message": "Missing required registration parameters."}

            # Set password hash
            if not PasswordManager.set_common_password(password):
                return {"status": "ERROR", "message": "Failed to set common office password."}

            user_obj = UserRegistration(
                full_name=user_data.get("full_name", ""),
                role=user_data.get("role", ""),
                department=user_data.get("department", ""),
                computer_name=user_data.get("computer_name", "")
            )
            self.profile_mgr.save_user_registration(user_obj)

            prof_obj = NetworkProfile(
                adapter_guid=profile_data.get("adapter_guid", ""),
                adapter_name=profile_data.get("adapter_name", "Ethernet"),
                mac_address=profile_data.get("mac_address", ""),
                ip_mode=profile_data.get("ip_mode", "Static"),
                ip_address=profile_data.get("ip_address"),
                subnet_mask=profile_data.get("subnet_mask"),
                gateway=profile_data.get("gateway"),
                primary_dns=profile_data.get("primary_dns"),
                secondary_dns=profile_data.get("secondary_dns"),
                proxy_enabled=bool(profile_data.get("proxy_enabled")),
                proxy_address=profile_data.get("proxy_address"),
                proxy_port=int(profile_data.get("proxy_port")) if profile_data.get("proxy_port") else None,
                proxy_bypass=profile_data.get("proxy_bypass")
            )
            self.profile_mgr.save_network_profile(prof_obj)

            self.history_mgr.log_configuration_change(ConfigurationHistory(
                old_config_json=None,
                new_config_json=json.dumps(prof_obj.to_dict()),
                change_reason="Initial Computer Registration",
                changed_by=user_obj.full_name,
                result_status="Success"
            ))

            self.history_mgr.log_event("INFO", "Service", "Registration", f"Computer registered for {user_obj.full_name} ({user_obj.computer_name})", "Success")

            # Apply network profile immediately
            self.engine._apply_restoration(prof_obj, prof_obj.adapter_name)

            return {"status": "SUCCESS", "message": "Initial computer registration completed successfully."}

        else:
            return {"status": "ERROR", "message": f"Unknown action: {action}"}


if WIN32_SERVICE_AVAILABLE:
    class NetGuardService(win32serviceutil.ServiceFramework):
        _svc_name_ = "NetGuardService"
        _svc_display_name_ = "NetGuard Network Protection Service"
        _svc_description_ = "Monitors and automatically restores authorized network and proxy configurations at Windows startup."

        def __init__(self, args):
            win32serviceutil.ServiceFramework.__init__(self, args)
            self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
            self.manager = NetGuardServiceManager()

        def SvcStop(self):
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            self.manager.stop()
            win32event.SetEvent(self.hWaitStop)

        def SvcDoStart(self):
            servicemanager.LogMsg(servicemanager.EVENTLOG_INFORMATION_TYPE,
                                  servicemanager.PYS_SERVICE_STARTED,
                                  (self._svc_name_, ''))
            self.manager.start()
            win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)

if __name__ == '__main__':
    if WIN32_SERVICE_AVAILABLE:
        win32serviceutil.HandleCommandLine(NetGuardService)
    else:
        logger.info("Running NetGuard Service in standalone CLI mode...")
        mgr = NetGuardServiceManager()
        mgr.start()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            mgr.stop()

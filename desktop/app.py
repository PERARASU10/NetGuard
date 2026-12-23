import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
from database.profile_manager import ProfileManager
from authentication.password_manager import PasswordManager
from desktop.registration import RegistrationWizard
from desktop.dashboard import DashboardWindow
from utils.logger import get_logger

logger = get_logger("DesktopApp")

def run_gui():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 9))
    app.setQuitOnLastWindowClosed(False)

    profile_mgr = ProfileManager()
    user_reg = profile_mgr.get_user_registration()
    profile = profile_mgr.get_registered_profile()
    pwd_set = PasswordManager.is_password_set()

    if not (user_reg and profile and pwd_set):
        logger.info("Initial registration missing; opening Registration Wizard...")
        wizard = RegistrationWizard()
        if wizard.exec() == RegistrationWizard.Accepted:
            dash = DashboardWindow()
            _setup_tray_and_show(app, dash, is_first_registration=True)
        else:
            sys.exit(0)
    else:
        logger.info("Computer registered; running automatic network restoration check on script run...")
        from authentication.ipc_client import IPCClient
        try:
            res = IPCClient.trigger_check()
            logger.info("Script run restoration check result: %s", res.get("result", {}).get("status"))
        except Exception as e:
            logger.error("Error running script startup restoration: %s", e)

        dash = DashboardWindow()
        _setup_tray_and_show(app, dash)

def _setup_tray_and_show(app, dash, is_first_registration: bool = False):
    from desktop.tray_icon import NetGuardTrayIcon
    from authentication.ipc_client import IPCClient

    tray = NetGuardTrayIcon()
    dash.tray_icon = tray

    def _restore_dash():
        dash.show()
        dash.raise_()
        dash.activateWindow()

    def _trigger_tray_check():
        res = IPCClient.trigger_check()
        status = res.get("result", {}).get("status", "Unknown")
        tray.show_notification("NetGuard Protection Check", f"Restoration Check Result: {status}")
        dash._load_dashboard_data()

    tray.open_dashboard_requested.connect(_restore_dash)
    tray.trigger_check_requested.connect(_trigger_tray_check)
    tray.open_logs_requested.connect(dash._on_activity_logs_clicked)
    tray.show()

    start_minimized = "--minimized" in sys.argv or "--autostart" in sys.argv
    if is_first_registration:
        logger.info("First time registration completed; hiding to system tray...")
        dash.hide()
        tray.show_notification(
            "Registration Complete",
            "NetGuard is now active and protecting your network configuration in the system tray."
        )
    elif start_minimized:
        logger.info("Started in minimized system tray mode.")
        dash.hide()
        tray.show_notification("NetGuard Active", "NetGuard is monitoring network settings in the background.")
    else:
        dash.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    run_gui()

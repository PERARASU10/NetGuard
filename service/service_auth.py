from authentication.password_manager import PasswordManager
from database.history_manager import HistoryManager
from utils.logger import get_logger

logger = get_logger("ServiceAuth")

class ServiceAuth:
    def __init__(self, history_manager: HistoryManager = None):
        self.history_manager = history_manager or HistoryManager()

    def authenticate_request(self, password: str, action_name: str = "Reconfiguration") -> bool:
        """
        Validates password independently on the Windows Service side.
        Logs failed or successful auth attempts to ActivityLogs.
        """
        success = PasswordManager.verify_password(password)
        if success:
            logger.info("ServiceAuth: Authenticated successfully for action '%s'", action_name)
            self.history_manager.log_event(
                level="INFO",
                component="ServiceAuth",
                action="Authentication",
                details=f"Successful password authentication for {action_name}",
                result="Success"
            )
        else:
            logger.warning("ServiceAuth: Failed password attempt for action '%s'", action_name)
            self.history_manager.log_event(
                level="WARNING",
                component="ServiceAuth",
                action="Authentication",
                details=f"Failed password attempt for {action_name}",
                result="Denied"
            )
        return success

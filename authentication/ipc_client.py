import sys
import json
import time
from typing import Dict, Any, Optional
from utils.logger import get_logger

logger = get_logger("IPCClient")

PIPE_NAME = r'\\.\pipe\NetGuardIPC'

try:
    import win32file
    import pywintypes
    WIN32_PIPE_AVAILABLE = True
except ImportError:
    WIN32_PIPE_AVAILABLE = False

# Fallback in-process message handler for local GUI testing without Windows Service installed
_local_fallback_handler = None
_using_fallback = False

def set_local_fallback_handler(handler):
    global _local_fallback_handler, _using_fallback
    _local_fallback_handler = handler
    _using_fallback = True

class IPCClient:
    @staticmethod
    def send_ipc_request(request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sends a JSON request to the NetGuard Windows Service via Named Pipe or fallback."""
        global _using_fallback

        if _using_fallback:
            if _local_fallback_handler is None:
                IPCClient._init_fallback_handler()
            if _local_fallback_handler:
                return _local_fallback_handler(request_data)
            return {"status": "ERROR", "message": "Fallback IPC handler unavailable."}

        if not WIN32_PIPE_AVAILABLE:
            _using_fallback = True
            if _local_fallback_handler is None:
                IPCClient._init_fallback_handler()
            if _local_fallback_handler:
                return _local_fallback_handler(request_data)
            return {"status": "ERROR", "message": "Named Pipes not available (win32file missing)."}

        try:
            handle = win32file.CreateFile(
                PIPE_NAME,
                win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                0,
                None,
                win32file.OPEN_EXISTING,
                0,
                None
            )
            req_bytes = json.dumps(request_data).encode('utf-8')
            win32file.WriteFile(handle, req_bytes)

            _, resp_data = win32file.ReadFile(handle, 65536)
            win32file.CloseHandle(handle)

            resp_str = resp_data.decode('utf-8')
            return json.loads(resp_str)
        except pywintypes.error as pe:
            _using_fallback = True
            logger.info("NetGuard Service pipe not active (%s); activating local fallback handler...", pe.strerror)
            if _local_fallback_handler is None:
                IPCClient._init_fallback_handler()
            if _local_fallback_handler:
                return _local_fallback_handler(request_data)
            return {"status": "ERROR", "message": f"Service connection error: {pe.strerror}"}
        except Exception as e:
            _using_fallback = True
            logger.warning("IPC client error: %s; activating fallback...", e)
            if _local_fallback_handler is None:
                IPCClient._init_fallback_handler()
            if _local_fallback_handler:
                return _local_fallback_handler(request_data)
            return {"status": "ERROR", "message": str(e)}

    @staticmethod
    def _init_fallback_handler():
        global _local_fallback_handler
        try:
            from service.windows_service import NetGuardServiceManager
            mgr = NetGuardServiceManager()
            _local_fallback_handler = mgr.handle_ipc_command
            logger.info("Initialized local fallback NetGuardServiceManager IPC handler.")
        except Exception as e:
            logger.error("Failed to initialize local fallback IPC handler: %s", e)

    @classmethod
    def ping_service(cls) -> bool:
        res = cls.send_ipc_request({"action": "PING"})
        return res.get("status") == "SUCCESS"

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        return cls.send_ipc_request({"action": "GET_STATUS"})

    @classmethod
    def trigger_check(cls) -> Dict[str, Any]:
        return cls.send_ipc_request({"action": "TRIGGER_CHECK"})

    @classmethod
    def reconfigure(cls, password: str, new_profile: dict, user_details: Optional[dict] = None) -> Dict[str, Any]:
        return cls.send_ipc_request({
            "action": "RECONFIGURE",
            "password": password,
            "new_profile": new_profile,
            "user_details": user_details
        })

    @classmethod
    def initial_register(cls, user_details: dict, network_profile: dict, password: str) -> Dict[str, Any]:
        return cls.send_ipc_request({
            "action": "INITIAL_REGISTER",
            "user_details": user_details,
            "network_profile": network_profile,
            "password": password
        })

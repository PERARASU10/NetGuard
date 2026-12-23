import sys
import json
import threading
import time
from typing import Callable, Optional, Dict, Any
from utils.logger import get_logger

logger = get_logger("IPCServer")

PIPE_NAME = r'\\.\pipe\NetGuardIPC'

try:
    import win32pipe
    import win32file
    import pywintypes
    WIN32_PIPE_AVAILABLE = True
except ImportError:
    WIN32_PIPE_AVAILABLE = False

class IPCServer:
    def __init__(self, handler_callback: Callable[[Dict[str, Any]], Dict[str, Any]]):
        self.handler_callback = handler_callback
        self.running = False
        self.thread: Optional[threading.Thread] = None

    def start(self):
        """Starts the IPC server listening in a background thread."""
        self.running = True
        self.thread = threading.Thread(target=self._run_server, daemon=True)
        self.thread.start()
        logger.info("IPC Server started on pipe %s", PIPE_NAME)

    def stop(self):
        """Stops the IPC server thread."""
        self.running = False
        logger.info("IPC Server stopping...")

    def _run_server(self):
        if not WIN32_PIPE_AVAILABLE:
            logger.warning("win32pipe not available; running in local fallback IPC server mode.")
            self._run_fallback_loop()
            return

        while self.running:
            try:
                # Create Named Pipe
                pipe_handle = win32pipe.CreateNamedPipe(
                    PIPE_NAME,
                    win32pipe.PIPE_ACCESS_DUPLEX,
                    win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT,
                    win32pipe.PIPE_UNLIMITED_INSTANCES,
                    65536,
                    65536,
                    0,
                    None
                )

                # Wait for client connection
                win32pipe.ConnectNamedPipe(pipe_handle, None)

                # Read message
                _, data = win32file.ReadFile(pipe_handle, 65536)
                if data:
                    request_str = data.decode('utf-8')
                    try:
                        request_json = json.loads(request_str)
                        response_json = self.handler_callback(request_json)
                    except Exception as e:
                        logger.error("Error processing IPC request: %s", e)
                        response_json = {"status": "ERROR", "message": str(e)}

                    response_bytes = json.dumps(response_json).encode('utf-8')
                    win32file.WriteFile(pipe_handle, response_bytes)

                win32file.FlushFileBuffers(pipe_handle)
                win32pipe.DisconnectNamedPipe(pipe_handle)
                win32file.CloseHandle(pipe_handle)
            except pywintypes.error as pe:
                if self.running:
                    time.sleep(0.5)
            except Exception as e:
                logger.error("IPC server loop exception: %s", e)
                time.sleep(0.5)

    def _run_fallback_loop(self):
        """Fallback for non-windows or mock test environments."""
        while self.running:
            time.sleep(1)

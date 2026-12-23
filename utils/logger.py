import logging
from logging.handlers import RotatingFileHandler
import sys
from utils.system_utils import get_logs_dir, ensure_directories

_logger_initialized = False

def setup_logger(name: str = "NetGuard") -> logging.Logger:
    """Configures and returns a structured logger for NetGuard."""
    global _logger_initialized
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        ensure_directories()
        log_file = get_logs_dir() / "netguard.log"

        formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # File Handler (5 MB max, 3 backups)
        try:
            file_handler = RotatingFileHandler(
                log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
            )
            file_handler.setFormatter(formatter)
            file_handler.setLevel(logging.INFO)
            logger.addHandler(file_handler)
        except Exception as e:
            sys.stderr.write(f"Failed to setup file logging: {e}\n")

        # Console Handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.INFO)
        logger.addHandler(console_handler)

    return logger

def get_logger(component_name: str) -> logging.Logger:
    """Convenience getter for component-specific logger."""
    return setup_logger(f"NetGuard.{component_name}")

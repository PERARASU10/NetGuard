import time
from typing import Optional, Dict, Any
from network.adapter_manager import AdapterManager
from utils.logger import get_logger

logger = get_logger("StartupManager")

class StartupManager:
    @staticmethod
    def wait_for_adapter(target_guid: Optional[str] = None, max_wait_sec: int = 60, poll_interval_sec: float = 2.0) -> Optional[Dict[str, Any]]:
        """
        Waits for the registered Ethernet adapter to become ready at Windows startup.
        Retries up to max_wait_sec before timing out.
        """
        logger.info("StartupManager: Checking for ready network adapter (Max wait: %ds)...", max_wait_sec)
        start_time = time.time()
        attempt = 1

        while (time.time() - start_time) < max_wait_sec:
            adapters = AdapterManager.list_ethernet_adapters()
            if adapters:
                if target_guid:
                    matched = next((a for a in adapters if a.get("guid", "").lower() == target_guid.lower()), None)
                    if matched:
                        logger.info("StartupManager: Target adapter %s detected on attempt %d.", target_guid, attempt)
                        return matched
                else:
                    # Pick first available adapter
                    first_adapter = adapters[0]
                    logger.info("StartupManager: Found ready adapter %s on attempt %d.", first_adapter.get("name"), attempt)
                    return first_adapter

            logger.info("StartupManager: Adapter not ready yet (attempt %d). Retrying in %.1fs...", attempt, poll_interval_sec)
            time.sleep(poll_interval_sec)
            attempt += 1

        logger.error("StartupManager: Timed out waiting for network adapter after %ds.", max_wait_sec)
        return None

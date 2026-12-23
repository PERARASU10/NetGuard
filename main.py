import sys
import argparse
from utils.system_utils import ensure_directories, apply_folder_permissions
from utils.logger import get_logger

logger = get_logger("Main")

def main():
    parser = argparse.ArgumentParser(description="NetGuard – Windows Network Protection System")
    parser.add_argument("--service", action="store_true", help="Run background Windows service process")
    parser.add_argument("--check", action="store_true", help="Run one-time startup restoration check from CLI")
    args, unknown = parser.parse_known_args()

    ensure_directories()
    apply_folder_permissions()

    if args.service:
        from service.windows_service import NetGuardServiceManager
        logger.info("Starting NetGuard Service Manager...")
        mgr = NetGuardServiceManager()
        mgr.start()
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            mgr.stop()
    elif args.check:
        from service.restoration_engine import RestorationEngine
        engine = RestorationEngine()
        res = engine.check_and_restore(force_wait=False)
        print(f"Restoration Check Result: {res.get('status')} - {res.get('message')}")
    else:
        from desktop.app import run_gui
        run_gui()

if __name__ == "__main__":
    main()

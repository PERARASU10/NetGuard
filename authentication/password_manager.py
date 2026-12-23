import os
import json
import hashlib
import hmac
from typing import Tuple, Optional
from utils.system_utils import get_auth_hash_path, ensure_directories
from utils.logger import get_logger

logger = get_logger("PasswordManager")

ITERATIONS = 100000
KEY_LENGTH = 32

class PasswordManager:
    @staticmethod
    def hash_password(password: str, salt: Optional[bytes] = None) -> Tuple[str, str]:
        """Hashes a password using PBKDF2-HMAC-SHA256 with a salt."""
        if salt is None:
            salt = os.urandom(16)
        derived_key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            ITERATIONS,
            dklen=KEY_LENGTH
        )
        return derived_key.hex(), salt.hex()

    @classmethod
    def set_common_password(cls, password: str) -> bool:
        """Sets or resets the common office authentication password."""
        if not password or len(password) < 4:
            logger.warning("Attempted to set an empty or invalid password.")
            return False

        try:
            ensure_directories()
            pwd_hash, salt_hex = cls.hash_password(password)
            data = {
                "hash": pwd_hash,
                "salt": salt_hex,
                "iterations": ITERATIONS
            }
            hash_file = get_auth_hash_path()
            with open(hash_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            logger.info("Common office password hash saved successfully.")
            return True
        except Exception as e:
            logger.error("Failed to save common password hash: %s", e)
            return False

    @classmethod
    def verify_password(cls, password: str) -> bool:
        """Verifies an entered password against stored PBKDF2 hash."""
        hash_file = get_auth_hash_path()
        if not hash_file.exists():
            logger.warning("Password verification failed: auth.hash does not exist.")
            return False

        try:
            with open(hash_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            stored_hash = data.get("hash")
            salt_hex = data.get("salt")
            if not stored_hash or not salt_hex:
                return False

            salt = bytes.fromhex(salt_hex)
            computed_hash, _ = cls.hash_password(password, salt=salt)
            match = hmac.compare_digest(stored_hash, computed_hash)
            if not match:
                logger.warning("Password verification failed: Incorrect password.")
            return match
        except Exception as e:
            logger.error("Error during password verification: %s", e)
            return False

    @classmethod
    def is_password_set(cls) -> bool:
        """Returns True if a common password hash has been initialized."""
        return get_auth_hash_path().exists()

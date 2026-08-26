# SecureLink — Device Pairing & PIN Authentication
import hashlib
import hmac
import os
import secrets
from src.utils.config import Config
from src.utils.logger import log_event

# In-memory PIN attempt tracker
_pin_attempts: dict[str, int] = {}
_blocked_devices: set[str] = set()

def generate_pin(length: int = 6) -> str:
    """Generate a cryptographically random numeric PIN."""
    return "".join([str(secrets.randbelow(10)) for _ in range(length)])

def hash_pin(pin: str, salt: bytes = None) -> tuple[bytes, bytes]:
    """PBKDF2-SHA256 hash of PIN. Returns (hash, salt)."""
    if salt is None:
        salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 200_000)
    return dk, salt

def verify_pin(pin: str, stored_hash: bytes, salt: bytes) -> bool:
    computed, _ = hash_pin(pin, salt)
    return hmac.compare_digest(computed, stored_hash)

def record_pin_attempt(device_id: str, success: bool) -> bool:
    """
    Track PIN attempts. Returns True if device is still allowed, False if blocked.
    """
    cfg = Config()
    max_attempts = cfg.get("max_pin_attempts", 3)
    if device_id in _blocked_devices:
        log_event("AUTH_BLOCKED", f"Blocked device tried again", device_id)
        return False
    if success:
        _pin_attempts.pop(device_id, None)
        log_event("AUTH_SUCCESS", "PIN verified", device_id)
        return True
    else:
        _pin_attempts[device_id] = _pin_attempts.get(device_id, 0) + 1
        attempts = _pin_attempts[device_id]
        log_event("AUTH_FAIL", f"Wrong PIN attempt {attempts}/{max_attempts}", device_id)
        if attempts >= max_attempts:
            _blocked_devices.add(device_id)
            log_event("AUTH_BLOCK", "Device blocked after too many wrong PINs", device_id)
            return False
        return True

def is_device_blocked(device_id: str) -> bool:
    return device_id in _blocked_devices

def unblock_device(device_id: str):
    _blocked_devices.discard(device_id)
    _pin_attempts.pop(device_id, None)

def pair_device(device_id: str, device_name: str, fingerprint: str):
    """Store a trusted device in config."""
    cfg = Config()
    paired = cfg.get("paired_devices", {})
    paired[device_id] = {"name": device_name, "fingerprint": fingerprint, "trusted": True}
    cfg.set("paired_devices", paired)
    log_event("PAIR", f"Paired with {device_name}", device_id)

def unpair_device(device_id: str):
    cfg = Config()
    paired = cfg.get("paired_devices", {})
    paired.pop(device_id, None)
    cfg.set("paired_devices", paired)
    log_event("UNPAIR", f"Unpaired device", device_id)

def is_trusted(device_id: str) -> bool:
    cfg = Config()
    paired = cfg.get("paired_devices", {})
    return paired.get(device_id, {}).get("trusted", False)

def get_paired_devices() -> dict:
    return Config().get("paired_devices", {})

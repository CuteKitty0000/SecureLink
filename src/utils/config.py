# SecureLink — Configuration & Persistence
import json
import os
import socket
from pathlib import Path

APP_NAME = "SecureLink"
APP_VERSION = "1.0.0"

def get_config_path() -> Path:
    """Returns path to config file (portable: next to exe or in src dir)."""
    base = Path(os.path.dirname(os.path.abspath(__file__))).parent.parent
    return base / "securelink_config.json"

DEFAULT_CONFIG = {
    "device_name": socket.gethostname(),
    "port": 55000,
    "discovery_port": 55001,
    "chat_port": 55002,
    "theme": "dark",
    "color_accent": "#00D4FF",
    "auto_accept": False,
    "max_pin_attempts": 3,
    "download_dir": str(Path.home() / "Downloads" / "SecureLink"),
    "paired_devices": {},   # {device_id: {name, fingerprint, trusted}}
    "audit_log_enabled": True,
}

class Config:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._data = {}
            cls._instance._path = get_config_path()
            cls._instance.load()
        return cls._instance

    def load(self):
        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as f:
                    stored = json.load(f)
                self._data = {**DEFAULT_CONFIG, **stored}
            except Exception:
                self._data = DEFAULT_CONFIG.copy()
        else:
            self._data = DEFAULT_CONFIG.copy()
        # Ensure download dir exists
        Path(self._data["download_dir"]).mkdir(parents=True, exist_ok=True)

    def save(self):
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def get_all(self) -> dict:
        return dict(self._data)

# SecureLink — Encrypted Audit Logger
import json
import os
from datetime import datetime
from pathlib import Path
from threading import Lock

_lock = Lock()

def get_log_path() -> Path:
    base = Path(os.path.dirname(os.path.abspath(__file__))).parent.parent
    log_dir = base / "logs"
    log_dir.mkdir(exist_ok=True)
    return log_dir / "audit.log"

def log_event(event_type: str, detail: str, peer: str = "local"):
    """Append a structured audit log entry."""
    entry = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "type": event_type,
        "peer": peer,
        "detail": detail,
    }
    with _lock:
        try:
            with open(get_log_path(), "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception:
            pass  # Never crash the app due to logging

def read_log(limit: int = 200) -> list[dict]:
    """Return the last N log entries."""
    path = get_log_path()
    if not path.exists():
        return []
    with _lock:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    entries = []
    for line in reversed(lines[-limit:]):
        try:
            entries.append(json.loads(line.strip()))
        except Exception:
            continue
    return entries

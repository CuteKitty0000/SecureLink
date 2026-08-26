# SecureLink — UDP Broadcast Peer Discovery
"""
Sends periodic LAN UDP broadcast beacons and listens for replies.
No internet required — purely subnet-local.
"""
import json
import socket
import threading
import time
import uuid
from src.utils.config import Config
from src.network.firewall import get_lan_ip, is_private_ip

BEACON_INTERVAL = 3       # seconds between broadcasts
PEER_TIMEOUT    = 10      # seconds before a peer is considered offline

_peers: dict[str, dict] = {}  # {device_id: {name, ip, port, last_seen, fingerprint}}
_callbacks: list = []          # (ip, device_id, device_name, fingerprint) -> None
_running = False
_lock = threading.Lock()

def _get_device_id() -> str:
    cfg = Config()
    did = cfg.get("device_id")
    if not did:
        did = str(uuid.uuid4())
        cfg.set("device_id", did)
    return did

def register_callback(cb):
    """Register a function(peers_dict) called whenever peer list changes."""
    _callbacks.append(cb)

def _notify():
    snapshot = get_peers()
    for cb in _callbacks:
        try:
            cb(snapshot)
        except Exception:
            pass

def get_peers() -> dict:
    with _lock:
        now = time.time()
        # Remove timed-out peers
        stale = [k for k, v in _peers.items() if now - v["last_seen"] > PEER_TIMEOUT]
        for k in stale:
            del _peers[k]
        return dict(_peers)

def _make_beacon(port: int) -> bytes:
    cfg = Config()
    payload = {
        "app": "SecureLink",
        "device_id": _get_device_id(),
        "name": cfg.get("device_name", socket.gethostname()),
        "port": port,
        "fingerprint": cfg.get("public_fingerprint", ""),
    }
    return json.dumps(payload).encode()

def _beacon_sender(port: int, discovery_port: int):
    global _running
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(1)
    while _running:
        try:
            data = _make_beacon(port)
            sock.sendto(data, ("<broadcast>", discovery_port))
        except Exception:
            pass
        time.sleep(BEACON_INTERVAL)
    sock.close()

def _beacon_listener(discovery_port: int):
    global _running
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("", discovery_port))
    except OSError:
        return
    sock.settimeout(1)
    my_id = _get_device_id()
    changed = False
    while _running:
        try:
            data, addr = sock.recvfrom(1024)
            peer_ip = addr[0]
            if not is_private_ip(peer_ip):
                continue  # Drop non-LAN beacons
            payload = json.loads(data.decode())
            if payload.get("app") != "SecureLink":
                continue
            pid = payload.get("device_id", "")
            if pid == my_id:
                continue  # Ignore own beacon
            with _lock:
                existing = _peers.get(pid)
                _peers[pid] = {
                    "name": payload.get("name", peer_ip),
                    "ip": peer_ip,
                    "port": payload.get("port", 55000),
                    "last_seen": time.time(),
                    "fingerprint": payload.get("fingerprint", ""),
                }
                changed = existing != _peers[pid]
            if changed:
                _notify()
        except (socket.timeout, json.JSONDecodeError):
            pass
        except Exception:
            pass
    sock.close()

def start_discovery():
    global _running
    if _running:
        return
    _running = True
    cfg = Config()
    port = cfg.get("port", 55000)
    discovery_port = cfg.get("discovery_port", 55001)
    threading.Thread(target=_beacon_sender, args=(port, discovery_port), daemon=True).start()
    threading.Thread(target=_beacon_listener, args=(discovery_port,), daemon=True).start()

def stop_discovery():
    global _running
    _running = False

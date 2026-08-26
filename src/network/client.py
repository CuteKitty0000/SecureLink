# SecureLink — TCP Client (Send files & chat messages)
import base64
import json
import os
import socket
import struct
import threading
from pathlib import Path

from src.security.encryption import (
    serialize_public_key, deserialize_public_key,
    rsa_encrypt, generate_aes_key, aes_encrypt, aes_decrypt,
    get_key_fingerprint, generate_rsa_keypair,
)
from src.network.firewall import is_private_ip
from src.utils.config import Config
from src.utils.logger import log_event

CHUNK_SIZE = 64 * 1024  # 64 KB chunks

# ────────────────────────── Session cache ─────────────────────────────────────
# {device_id: {"sock", "key", "conn_lock"}}
_sessions: dict[str, dict] = {}
_sessions_lock = threading.Lock()

def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Connection closed")
        buf += chunk
    return buf

def _send_frame(sock: socket.socket, key: bytes, payload: dict):
    data = json.dumps(payload).encode()
    encrypted = aes_encrypt(key, data)
    sock.sendall(struct.pack(">I", len(encrypted)) + encrypted)

def _recv_frame(sock: socket.socket, key: bytes) -> dict:
    raw_len = _recv_exact(sock, 4)
    length = struct.unpack(">I", raw_len)[0]
    if length > 500 * 1024 * 1024:
        raise ValueError("Frame too large")
    encrypted = _recv_exact(sock, length)
    data = aes_decrypt(key, encrypted)
    return json.loads(data.decode())

def connect(peer_ip: str, peer_port: int, peer_id: str, on_pin_needed=None) -> dict | None:
    """
    Establish an encrypted session with a peer.
    on_pin_needed(pin_required) -> str  (UI provides the PIN to submit)
    Returns session dict or None on failure.
    """
    if not is_private_ip(peer_ip):
        log_event("CLIENT_ERROR", f"Refused to connect to non-LAN IP {peer_ip}", peer_id)
        return None

    # Generate ephemeral client key pair
    my_priv, my_pub = generate_rsa_keypair()
    cfg = Config()
    device_id = cfg.get("device_id", "unknown")
    device_name = cfg.get("device_name", socket.gethostname())

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect((peer_ip, peer_port))

        # ── RSA key exchange ──────────────────────────────────────────────────
        peer_pub_len = struct.unpack(">I", _recv_exact(sock, 4))[0]
        peer_pub_pem = _recv_exact(sock, peer_pub_len)
        peer_pub_key = deserialize_public_key(peer_pub_pem)

        # Send our public key
        our_pub_pem = serialize_public_key(my_pub)
        sock.sendall(struct.pack(">I", len(our_pub_pem)) + our_pub_pem)

        # ── AES session key ───────────────────────────────────────────────────
        session_key = generate_aes_key()
        enc_key = rsa_encrypt(peer_pub_key, session_key)
        sock.sendall(struct.pack(">I", len(enc_key)) + enc_key)

        # ── Hello ─────────────────────────────────────────────────────────────
        _send_frame(sock, session_key, {
            "type": "hello",
            "device_id": device_id,
            "name": device_name,
        })

        # ── Pairing flow ──────────────────────────────────────────────────────
        resp = _recv_frame(sock, session_key)
        if resp.get("type") == "pair_request":
            pin = on_pin_needed() if on_pin_needed else ""
            _send_frame(sock, session_key, {"type": "pin", "pin": pin})
            pair_resp = _recv_frame(sock, session_key)
            if pair_resp.get("type") != "pair_ok":
                log_event("PAIR_FAIL", "Pairing rejected by peer", peer_id)
                sock.close()
                return None
        elif resp.get("type") == "pair_denied":
            sock.close()
            return None
        elif resp.get("type") == "error":
            sock.close()
            return None

        # ── Success ───────────────────────────────────────────────────────────
        sock.settimeout(None)
        session = {
            "sock": sock,
            "key": session_key,
            "conn_lock": threading.Lock(),
            "peer_ip": peer_ip,
            "peer_id": peer_id,
        }
        with _sessions_lock:
            _sessions[peer_id] = session
        log_event("CONNECT", f"Session established with {peer_ip}", peer_id)
        return session

    except Exception as e:
        log_event("CLIENT_ERROR", str(e), peer_id)
        return None

def send_chat(peer_id: str, text: str) -> bool:
    session = _sessions.get(peer_id)
    if not session:
        return False
    with session["conn_lock"]:
        try:
            _send_frame(session["sock"], session["key"], {"type": "chat", "text": text})
            log_event("CHAT_SEND", f"Sent msg to {peer_id}: {text[:50]}", peer_id)
            return True
        except Exception as e:
            log_event("CLIENT_ERROR", str(e), peer_id)
            return False

def send_file(peer_id: str, file_path: str,
              on_progress=None, on_done=None, on_error=None):
    """Non-blocking file send in a background thread."""
    def _send():
        session = _sessions.get(peer_id)
        if not session:
            if on_error:
                on_error("Not connected to peer")
            return
        path = Path(file_path)
        if not path.exists():
            if on_error:
                on_error("File not found")
            return
        total = path.stat().st_size
        filename = path.name
        log_event("FILE_SEND_START", f"Sending {filename} ({total} bytes)", peer_id)
        with session["conn_lock"]:
            try:
                _send_frame(session["sock"], session["key"], {
                    "type": "file_start",
                    "filename": filename,
                    "size": total,
                })
                sent = 0
                with open(path, "rb") as f:
                    while True:
                        chunk = f.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        _send_frame(session["sock"], session["key"], {
                            "type": "file_chunk",
                            "data": base64.b64encode(chunk).decode(),
                        })
                        sent += len(chunk)
                        if on_progress:
                            on_progress(filename, sent, total)
                log_event("FILE_SEND_DONE", f"Sent {filename}", peer_id)
                if on_done:
                    on_done(filename)
            except Exception as e:
                log_event("FILE_SEND_ERROR", str(e), peer_id)
                if on_error:
                    on_error(str(e))

    threading.Thread(target=_send, daemon=True).start()

def disconnect(peer_id: str):
    session = _sessions.pop(peer_id, None)
    if session:
        try:
            _send_frame(session["sock"], session["key"], {"type": "disconnect"})
        except Exception:
            pass
        try:
            session["sock"].close()
        except Exception:
            pass
        log_event("DISCONNECT", "Disconnected from peer", peer_id)

def get_active_sessions() -> list[str]:
    return list(_sessions.keys())

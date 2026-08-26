# SecureLink — TCP Server (Receive files & chat messages)
"""
Listens for incoming connections, performs RSA key exchange,
then handles encrypted file/message transfers.
"""
import json
import os
import socket
import struct
import threading
from pathlib import Path

from src.security.encryption import (
    generate_rsa_keypair, serialize_public_key, deserialize_public_key,
    rsa_encrypt, rsa_decrypt, generate_aes_key, aes_encrypt, aes_decrypt,
    get_key_fingerprint,
)
from src.security.auth import is_device_blocked, record_pin_attempt, pair_device
from src.network.firewall import enforce_lan_only
from src.utils.config import Config
from src.utils.logger import log_event

# Callbacks set by UI
on_file_received = None     # fn(peer_name, filename, path)
on_message_received = None  # fn(peer_name, peer_id, text)
on_transfer_progress = None # fn(filename, bytes_done, total)
on_pair_request = None      # fn(peer_id, peer_name, pin) -> bool (approved)

_server_thread = None
_running = False
_private_key = None
_public_key = None
_fingerprint = ""

def get_server_keys():
    return _private_key, _public_key, _fingerprint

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

def _handle_client(conn: socket.socket, addr: tuple):
    peer_ip = addr[0]
    if not enforce_lan_only(conn, addr):
        return
    try:
        # ── Step 1: RSA key exchange ──────────────────────────────────────────
        # Send our public key
        our_pub_pem = serialize_public_key(_public_key)
        conn.sendall(struct.pack(">I", len(our_pub_pem)) + our_pub_pem)

        # Receive peer's public key
        peer_pub_len = struct.unpack(">I", _recv_exact(conn, 4))[0]
        peer_pub_pem = _recv_exact(conn, peer_pub_len)
        peer_pub_key = deserialize_public_key(peer_pub_pem)
        peer_fingerprint = get_key_fingerprint(peer_pub_key)

        # ── Step 2: AES session key exchange ─────────────────────────────────
        # Receive AES key encrypted with our public key
        enc_key_len = struct.unpack(">I", _recv_exact(conn, 4))[0]
        enc_key = _recv_exact(conn, enc_key_len)
        session_key = rsa_decrypt(_private_key, enc_key)

        # ── Step 3: Receive hello frame ───────────────────────────────────────
        hello = _recv_frame(conn, session_key)
        peer_id = hello.get("device_id", peer_ip)
        peer_name = hello.get("name", peer_ip)

        if is_device_blocked(peer_id):
            _send_frame(conn, session_key, {"type": "error", "msg": "blocked"})
            conn.close()
            log_event("CONNECT_BLOCKED", "Blocked device tried to connect", peer_id)
            return

        # ── Step 4: PIN pairing if needed ─────────────────────────────────────
        cfg = Config()
        paired = cfg.get("paired_devices", {})
        needs_pairing = peer_id not in paired

        if needs_pairing:
            # Generate PIN and ask UI to show it
            from src.security.auth import generate_pin, hash_pin
            pin = generate_pin()
            pin_hash, pin_salt = hash_pin(pin)

            _send_frame(conn, session_key, {"type": "pair_request", "pin_required": True})

            # Ask UI layer for approval
            approved = False
            if on_pair_request:
                approved = on_pair_request(peer_id, peer_name, pin)

            if not approved:
                _send_frame(conn, session_key, {"type": "pair_denied"})
                conn.close()
                return

            # Receive PIN from peer
            pin_frame = _recv_frame(conn, session_key)
            submitted_pin = pin_frame.get("pin", "")
            from src.security.auth import verify_pin
            ok = verify_pin(submitted_pin, pin_hash, pin_salt)
            record_pin_attempt(peer_id, ok)

            if not ok:
                _send_frame(conn, session_key, {"type": "pair_failed"})
                conn.close()
                return

            pair_device(peer_id, peer_name, peer_fingerprint)
            _send_frame(conn, session_key, {"type": "pair_ok"})

        else:
            _send_frame(conn, session_key, {"type": "pair_ok"})

        log_event("CONNECT", f"Connected with {peer_name}", peer_id)

        # ── Step 5: Main message loop ─────────────────────────────────────────
        while True:
            frame = _recv_frame(conn, session_key)
            ftype = frame.get("type")

            if ftype == "chat":
                msg = frame.get("text", "")
                log_event("CHAT_RECV", f"Msg from {peer_name}: {msg[:50]}", peer_id)
                if on_message_received:
                    on_message_received(peer_name, peer_id, msg)

            elif ftype == "file_start":
                fname = os.path.basename(frame.get("filename", "file"))
                fsize = int(frame.get("size", 0))
                _receive_file(conn, session_key, peer_name, peer_id, fname, fsize)

            elif ftype == "ping":
                _send_frame(conn, session_key, {"type": "pong"})

            elif ftype == "disconnect":
                break

    except (ConnectionError, ConnectionResetError, BrokenPipeError):
        pass
    except Exception as e:
        log_event("SERVER_ERROR", str(e), peer_ip)
    finally:
        try:
            conn.close()
        except Exception:
            pass
        log_event("DISCONNECT", "Peer disconnected", peer_ip)

def _receive_file(conn, key, peer_name, peer_id, filename, total_size):
    cfg = Config()
    dl_dir = Path(cfg.get("download_dir"))
    dl_dir.mkdir(parents=True, exist_ok=True)
    dest = dl_dir / filename
    # Avoid overwrite
    if dest.exists():
        stem, suffix = dest.stem, dest.suffix
        i = 1
        while dest.exists():
            dest = dl_dir / f"{stem}_{i}{suffix}"
            i += 1

    received = 0
    log_event("FILE_START", f"Receiving {filename} ({total_size} bytes)", peer_id)
    with open(dest, "wb") as f:
        while received < total_size:
            chunk_frame = _recv_frame(conn, key)
            if chunk_frame.get("type") != "file_chunk":
                break
            import base64
            chunk_data = base64.b64decode(chunk_frame.get("data", ""))
            f.write(chunk_data)
            received += len(chunk_data)
            if on_transfer_progress:
                on_transfer_progress(filename, received, total_size)

    log_event("FILE_DONE", f"Received {filename} -> {dest}", peer_id)
    if on_file_received:
        on_file_received(peer_name, filename, str(dest))

def _server_loop():
    global _running
    cfg = Config()
    port = cfg.get("port", 55000)
    lan_ip = "0.0.0.0"
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((lan_ip, port))
    srv.listen(10)
    srv.settimeout(1)
    log_event("SERVER_START", f"Listening on {lan_ip}:{port}", "local")
    while _running:
        try:
            conn, addr = srv.accept()
            t = threading.Thread(target=_handle_client, args=(conn, addr), daemon=True)
            t.start()
        except socket.timeout:
            continue
        except Exception as e:
            log_event("SERVER_ERROR", str(e), "local")
    srv.close()

def start_server():
    global _server_thread, _running, _private_key, _public_key, _fingerprint
    from src.security.encryption import generate_rsa_keypair, get_key_fingerprint
    _private_key, _public_key = generate_rsa_keypair()
    _fingerprint = get_key_fingerprint(_public_key)
    # Save fingerprint to config for beacon
    cfg = Config()
    cfg.set("public_fingerprint", _fingerprint)
    _running = True
    _server_thread = threading.Thread(target=_server_loop, daemon=True)
    _server_thread.start()

def stop_server():
    global _running
    _running = False

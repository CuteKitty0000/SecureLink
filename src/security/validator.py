# SecureLink — Packet Integrity Validator (HMAC-SHA256)
import hmac
import hashlib
import struct

HMAC_KEY_LEN = 32  # 256-bit

def compute_hmac(key: bytes, data: bytes) -> bytes:
    """Compute HMAC-SHA256 digest."""
    return hmac.new(key, data, hashlib.sha256).digest()

def verify_hmac(key: bytes, data: bytes, expected: bytes) -> bool:
    """Constant-time HMAC comparison."""
    computed = compute_hmac(key, data)
    return hmac.compare_digest(computed, expected)

# ─────────────── Signed frame: [4B len][32B hmac][payload] ───────────────────

def sign_frame(hmac_key: bytes, payload: bytes) -> bytes:
    sig = compute_hmac(hmac_key, payload)
    length = struct.pack(">I", len(sig) + len(payload))
    return length + sig + payload

def validate_frame(hmac_key: bytes, frame_body: bytes) -> tuple[bool, bytes]:
    """
    frame_body = [32B hmac][payload]
    Returns (valid, payload).
    """
    if len(frame_body) < HMAC_KEY_LEN:
        return False, b""
    sig = frame_body[:HMAC_KEY_LEN]
    payload = frame_body[HMAC_KEY_LEN:]
    return verify_hmac(hmac_key, payload, sig), payload

def is_lan_address(ip: str) -> bool:
    """
    Allow RFC-1918 private addresses AND link-local (169.254.x.x).
    169.254.x.x = Windows APIPA — assigned automatically when two PCs are
    directly connected via Ethernet with no router/DHCP. Still LAN-only.
    Blocks loopback and routable public IPs only.
    """
    import ipaddress
    try:
        addr = ipaddress.ip_address(ip)
        # Allow private (192.168.x.x, 10.x.x.x, 172.16-31.x.x)
        # AND link-local (169.254.x.x) for direct Ethernet without DHCP
        return (addr.is_private or addr.is_link_local) and not addr.is_loopback
    except ValueError:
        return False

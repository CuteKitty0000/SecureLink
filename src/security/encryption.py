# SecureLink — AES-256-GCM Encryption + RSA-2048 Key Exchange
import os
import struct
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

# ─────────────────────── RSA key pair ────────────────────────────────────────

def generate_rsa_keypair():
    """Generate a fresh RSA-2048 key pair for this session."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()

def serialize_public_key(public_key) -> bytes:
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

def deserialize_public_key(pem_bytes: bytes):
    return serialization.load_pem_public_key(pem_bytes)

def rsa_encrypt(public_key, data: bytes) -> bytes:
    """Encrypt small payload (AES key) with RSA-OAEP-SHA256."""
    return public_key.encrypt(
        data,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

def rsa_decrypt(private_key, ciphertext: bytes) -> bytes:
    return private_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

def rsa_sign(private_key, data: bytes) -> bytes:
    return private_key.sign(
        data,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
        hashes.SHA256(),
    )

def rsa_verify(public_key, signature: bytes, data: bytes) -> bool:
    try:
        public_key.verify(
            signature,
            data,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
            hashes.SHA256(),
        )
        return True
    except Exception:
        return False

def get_key_fingerprint(public_key) -> str:
    """SHA-256 fingerprint of the public key (hex)."""
    der = public_key.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    digest = hashes.Hash(hashes.SHA256())
    digest.update(der)
    return digest.finalize().hex()

# ─────────────────────── AES-256-GCM ─────────────────────────────────────────

def generate_aes_key() -> bytes:
    """Generate a random 256-bit AES key."""
    return os.urandom(32)

def aes_encrypt(key: bytes, plaintext: bytes) -> bytes:
    """Encrypt plaintext; returns nonce(12) + ciphertext+tag."""
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ct = aesgcm.encrypt(nonce, plaintext, None)
    return nonce + ct

def aes_decrypt(key: bytes, data: bytes) -> bytes:
    """Decrypt nonce(12) + ciphertext+tag."""
    nonce, ct = data[:12], data[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ct, None)

# ─────────────────────── Frame protocol ──────────────────────────────────────
# Wire format: [4-byte big-endian length][encrypted payload]

def pack_frame(key: bytes, payload: bytes) -> bytes:
    encrypted = aes_encrypt(key, payload)
    return struct.pack(">I", len(encrypted)) + encrypted

def unpack_frame(key: bytes, data: bytes) -> bytes:
    """data must be exactly the frame content (no length prefix)."""
    return aes_decrypt(key, data)

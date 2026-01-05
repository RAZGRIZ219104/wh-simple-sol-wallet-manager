"""Encryption/decryption utilities using password-based AES-GCM."""
import os
import base64
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SALT_SIZE = 16
NONCE_SIZE = 12
KEY_SIZE = 32  # AES-256


def derive_key(password: str, salt: bytes) -> bytes:
    """Derive a 256-bit key from password using PBKDF2."""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations=100_000, dklen=KEY_SIZE)


def encrypt(plaintext: bytes, password: str) -> str:
    """Encrypt plaintext with password. Returns base64(salt + nonce + ciphertext)."""
    salt = os.urandom(SALT_SIZE)
    key = derive_key(password, salt)
    nonce = os.urandom(NONCE_SIZE)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)
    return base64.b64encode(salt + nonce + ciphertext).decode()


def decrypt(token: str, password: str) -> bytes:
    """Decrypt base64 token with password. Raises on wrong password."""
    raw = base64.b64decode(token)
    salt = raw[:SALT_SIZE]
    nonce = raw[SALT_SIZE : SALT_SIZE + NONCE_SIZE]
    ciphertext = raw[SALT_SIZE + NONCE_SIZE :]
    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None)

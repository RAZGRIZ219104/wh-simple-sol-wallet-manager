"""Wallet generation and loading utilities."""
from pathlib import Path
from nacl.signing import SigningKey
import base58
from .crypto import encrypt, decrypt

ENV_FILE = Path(".env")       # Active file used by CLI
ENV_NEW_FILE = Path(".env.new")  # Generated file (won't overwrite .env)
WALLET_COUNT = 10


def generate_wallets(password: str) -> list[dict]:
    """Generate 10 Solana keypairs. Returns list of {pubkey, encrypted_secret}."""
    wallets = []
    for _ in range(WALLET_COUNT):
        sk = SigningKey.generate()
        pk = sk.verify_key
        seed = sk.encode()  # 32 bytes
        pub = pk.encode()   # 32 bytes
        secret = seed + pub  # 64 bytes (Solana secret key format)
        pubkey_b58 = base58.b58encode(pub).decode()
        encrypted = encrypt(secret, password)
        wallets.append({"pubkey": pubkey_b58, "encrypted_secret": encrypted})
    return wallets


def save_wallets(wallets: list[dict], path: Path = ENV_NEW_FILE) -> None:
    """Save to .env.new (won't overwrite .env). Rename manually when ready."""
    lines = []
    for i, w in enumerate(wallets, start=1):
        lines.append(f"ST{i}={w['encrypted_secret']}")
    path.write_text("\n".join(lines) + "\n")


def load_wallets(path: Path = ENV_FILE) -> list[dict]:
    """Load wallets from .env.new. Returns list of {encrypted_secret}."""
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run 'generate' first.")
    content = path.read_text()
    wallets = []
    for line in content.strip().split("\n"):
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.startswith("ST"):
            wallets.append({"encrypted_secret": value})
    return wallets


def decrypt_secret(encrypted_secret: str, password: str) -> bytes:
    """Decrypt a wallet secret (64 bytes)."""
    return decrypt(encrypted_secret, password)


def get_keypair(encrypted_secret: str, password: str):
    """Return (privkey_bytes, pubkey_bytes) from encrypted secret."""
    secret = decrypt_secret(encrypted_secret, password)
    seed = secret[:32]
    pub = secret[32:]
    return seed, pub

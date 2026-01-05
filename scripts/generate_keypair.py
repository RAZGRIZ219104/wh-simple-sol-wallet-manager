#!/usr/bin/env python3
"""Generate an Ed25519 keypair (Solana-compatible) and write to .env.new

Writes:
- SOLANA_PRIVATE_KEY (base64 of the 32-byte seed)
- SOLANA_PUBLIC_KEY (base58 of the 32-byte public key)
- SOLANA_SECRET_KEY (base58 of 64-byte secret seed+pubkey)
"""
from nacl.signing import SigningKey
import base64
import base58
from pathlib import Path

env_path = Path('.env.new')

sk = SigningKey.generate()
pk = sk.verify_key
seed = sk.encode()  # 32 bytes
pub = pk.encode()   # 32 bytes
secret = seed + pub # 64 bytes

priv_b64 = base64.b64encode(seed).decode()
pub_b58 = base58.b58encode(pub).decode()
secret_b58 = base58.b58encode(secret).decode()

content = (
    f"SOLANA_PRIVATE_KEY={priv_b64}\n"
    f"SOLANA_PUBLIC_KEY={pub_b58}\n"
    f"SOLANA_SECRET_KEY={secret_b58}\n"
)

env_path.write_text(content)
print(f"Wrote {env_path} with SOLANA_PRIVATE_KEY and SOLANA_PUBLIC_KEY")
print("(SOLANA_PRIVATE_KEY is base64 of the 32-byte seed; SOLANA_PUBLIC_KEY is base58)")

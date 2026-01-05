"""Example: load `.env.new` and print keys"""
from pathlib import Path
from dotenv import load_dotenv
import os

env_file = Path('.env')
if not env_file.exists():
    print(".env not found. Run `python3 scripts/generate_keypair.py` first.")
    raise SystemExit(1)

load_dotenv(dotenv_path=env_file)
priv = os.getenv('SOLANA_PRIVATE_KEY')
pub = os.getenv('SOLANA_PUBLIC_KEY')
secret = os.getenv('SOLANA_SECRET_KEY')

print('SOLANA_PUBLIC_KEY:', pub)
print('SOLANA_PRIVATE_KEY:', priv)
print('SOLANA_SECRET_KEY:', secret)

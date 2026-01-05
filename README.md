# Streasure

A CLI tool for managing encrypted keys and checking balances.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Usage

```bash
streasure
```

### Menu Options

```
========================================
            STREASURE
========================================
  1. Generate 10 encrypted keys
  2. Check all balances
  3. Check one balance
  4. Transfer
  5. Decrypt to file
  0. Exit
========================================
```

| Option | Description                                                     |
| ------ | --------------------------------------------------------------- |
| 1      | Generate 10 new keys, encrypt with password, save to `.env.new` |
| 2      | Check SOL & USDC balances for all 10 addresses                  |
| 3      | Check balance for a specific address                            |
| 4      | Transfer SOL or USDC from one address                           |
| 5      | Decrypt keys to `.env.dec` (plain text export)                  |

## Files

| File       | Description                                        |
| ---------- | -------------------------------------------------- |
| `.env`     | Active encrypted keys (used by CLI)                |
| `.env.new` | Newly generated keys (rename to `.env` when ready) |
| `.env.dec` | Decrypted keys in plain text (option 5)            |

## Project Structure

```
streasure/
├── streasure/
│   ├── __init__.py
│   ├── cli.py          # Interactive CLI
│   ├── crypto.py       # AES-256-GCM encryption
│   ├── wallet.py       # Key generation & storage
│   └── solana_rpc.py   # RPC helpers
├── pyproject.toml
├── requirements.txt
└── .gitignore
```

## Security

- Keys are encrypted with AES-256-GCM using PBKDF2 (100k iterations)
- Never commit `.env`, `.env.new`, or `.env.dec` to version control
- Keep your password safe — there is no recovery option

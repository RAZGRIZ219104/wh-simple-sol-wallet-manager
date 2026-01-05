#!/usr/bin/env python3
"""Streasure CLI."""
import getpass
import sys
import base58
from pathlib import Path
from tabulate import tabulate

from .wallet import generate_wallets, save_wallets, load_wallets, get_keypair, ENV_FILE, ENV_NEW_FILE
from .solana_rpc import get_sol_balance, get_usdc_balance, transfer_sol, transfer_usdc


# Global state after login
UNLOCKED: list[dict] = []  # [{seed, pub, pubkey_b58}, ...]


def show_menu():
    """Display the main menu."""
    print("\n" + "=" * 40)
    print("            STREASURE")
    print("=" * 40)
    print("  1. Generate 10 encrypted keys")
    print("  2. Check all balances")
    print("  3. Check one balance")
    print("  4. Transfer")
    print("  5. Decrypt to file")
    print("  0. Exit")
    print("=" * 40)


def cmd_generate():
    """Generate 10 encrypted keys."""
    global UNLOCKED
    print("\n--- Generate 10 Encrypted Keys ---")
    password = getpass.getpass("Enter password: ")
    password2 = getpass.getpass("Confirm password: ")
    if password != password2:
        print("Passwords do not match.")
        return
    items = generate_wallets(password)
    save_wallets(items)
    print(f"\nGenerated {len(items)} keys and saved to {ENV_NEW_FILE}")
    print(f"(Rename to {ENV_FILE} when ready to use)")
    print("\nAddresses:")
    for i, w in enumerate(items, start=1):
        print(f"  {i}. {w['pubkey']}")
    
    # Unlock the newly generated keys
    UNLOCKED = []
    for w in items:
        seed, pub = get_keypair(w["encrypted_secret"], password)
        pubkey_b58 = base58.b58encode(pub).decode()
        UNLOCKED.append({"seed": seed, "pub": pub, "pubkey_b58": pubkey_b58})
    print("\nReady.")


import time

def cmd_balances():
    """Check all balances."""
    if not UNLOCKED:
        print("Not unlocked. Generate first (option 1).")
        return
    print("\n--- All Balances ---")
    rows = []
    for i, w in enumerate(UNLOCKED, start=1):
        pubkey = w["pubkey_b58"]
        print(f"  Fetching {i}/{len(UNLOCKED)}...", end="\r")
        sol = get_sol_balance(pubkey)
        time.sleep(0.3)  # Rate limit protection
        usdc = get_usdc_balance(pubkey)
        time.sleep(0.3)  # Rate limit protection
        sol_str = f"{sol:.6f}" if sol is not None else "ERR"
        usdc_str = f"{usdc:.2f}" if usdc is not None else "ERR"
        rows.append([i, pubkey[:8] + "..." + pubkey[-4:], sol_str, usdc_str])
    print(" " * 30, end="\r")
    print(tabulate(rows, headers=["#", "Address", "SOL", "USDC"], tablefmt="simple"))


def cmd_balance():
    """Check balance of a specific entry."""
    if not UNLOCKED:
        print("Not unlocked. Generate first (option 1).")
        return
    print("\n--- Check One Balance ---")
    try:
        idx = int(input(f"Enter number (1-{len(UNLOCKED)}): "))
    except ValueError:
        print("Invalid input.")
        return
    if idx < 1 or idx > len(UNLOCKED):
        print(f"Invalid number. Choose 1-{len(UNLOCKED)}.")
        return
    w = UNLOCKED[idx - 1]
    pubkey = w["pubkey_b58"]
    print("Fetching...")
    sol = get_sol_balance(pubkey)
    usdc = get_usdc_balance(pubkey)
    sol_str = f"{sol:.6f}" if sol is not None else "ERR"
    usdc_str = f"{usdc:.2f}" if usdc is not None else "ERR"
    print(f"\n{idx}: {pubkey}")
    print(f"  SOL:  {sol_str}")
    print(f"  USDC: {usdc_str}")


def cmd_transfer():
    """Transfer SOL or USDC."""
    if not UNLOCKED:
        print("Not unlocked. Generate first (option 1).")
        return
    print("\n--- Transfer ---")

    # Select entry
    try:
        idx = int(input(f"Enter number (1-{len(UNLOCKED)}): "))
    except ValueError:
        print("Invalid input.")
        return
    if idx < 1 or idx > len(UNLOCKED):
        print(f"Invalid number. Choose 1-{len(UNLOCKED)}.")
        return
    w = UNLOCKED[idx - 1]

    # Select token
    token_choice = input("Token to transfer (1=SOL, 2=USDC): ").strip()
    if token_choice == "1":
        token = "SOL"
    elif token_choice == "2":
        token = "USDC"
    else:
        print("Invalid token choice.")
        return

    # Amount
    try:
        amount = float(input(f"Amount of {token} to send: "))
    except ValueError:
        print("Invalid amount.")
        return

    # Destination
    to_pubkey = input("Destination public key: ").strip()
    if len(to_pubkey) < 32:
        print("Invalid destination public key.")
        return

    print(f"\nTransferring {amount} {token} from {idx} to {to_pubkey}...")
    try:
        if token == "SOL":
            sig = transfer_sol(w["seed"], w["pub"], to_pubkey, amount)
        else:
            sig = transfer_usdc(w["seed"], w["pub"], to_pubkey, amount)
        print(f"Success! Sig: {sig}")
    except Exception as e:
        print(f"Failed: {e}")


def cmd_decrypt():
    """Decrypt .env to .env.dec with private keys in plain text."""
    if not UNLOCKED:
        print("Not unlocked. Generate first (option 1).")
        return
    print("\n--- Decrypt to File ---")
    
    from pathlib import Path
    dec_file = Path(".env.dec")
    
    lines = []
    for i, w in enumerate(UNLOCKED, start=1):
        # Combine seed + pub to get 64-byte secret key, encode as base58
        secret = w["seed"] + w["pub"]
        secret_b58 = base58.b58encode(secret).decode()
        pubkey = w["pubkey_b58"]
        lines.append(f"ST{i}_PUB={pubkey}")
        lines.append(f"ST{i}_SEC={secret_b58}")
    
    dec_file.write_text("\n".join(lines) + "\n")
    print(f"Decrypted keys saved to {dec_file}")
    print("WARNING: This file contains private keys in plain text. Keep it safe!")


def unlock(password: str) -> bool:
    """Try to decrypt all entries. Returns True on success."""
    global UNLOCKED
    try:
        encrypted = load_wallets()
    except FileNotFoundError:
        return False
    
    UNLOCKED = []
    for w in encrypted:
        try:
            seed, pub = get_keypair(w["encrypted_secret"], password)
            pubkey_b58 = base58.b58encode(pub).decode()
            UNLOCKED.append({"seed": seed, "pub": pub, "pubkey_b58": pubkey_b58})
        except Exception:
            UNLOCKED = []
            return False
    return True


def main():
    """Main entry point."""
    global UNLOCKED
    
    print("=" * 40)
    print("            STREASURE")
    print("=" * 40)
    
    # Check if .env.new exists
    if not ENV_FILE.exists():
        print(f"\nNo data file found ({ENV_FILE}).")
        print("You need to generate first.\n")
        cmd_generate()
        if not UNLOCKED:
            print("Failed. Exiting.")
            sys.exit(1)
    else:
        # Require password to unlock
        print("\nEnter password.")
        password = getpass.getpass("Password: ")
        if not unlock(password):
            print("Wrong password or corrupted file. Exiting.")
            sys.exit(1)
        print(f"Unlocked {len(UNLOCKED)} entries.\n")
    
    # Main loop
    while True:
        show_menu()
        choice = input("Choose an option (0-5): ").strip()

        if choice == "1":
            cmd_generate()
        elif choice == "2":
            cmd_balances()
        elif choice == "3":
            cmd_balance()
        elif choice == "4":
            cmd_transfer()
        elif choice == "5":
            cmd_decrypt()
        elif choice == "0":
            print("Goodbye!")
            sys.exit(0)
        else:
            print("Invalid choice. Please enter 0-5.")


if __name__ == "__main__":
    main()

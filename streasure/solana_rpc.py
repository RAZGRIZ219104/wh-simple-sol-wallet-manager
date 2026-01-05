"""RPC helpers for balance and transfers."""
import httpx
import base58
from nacl.signing import SigningKey
import struct
import time

# Mainnet RPC (you can switch to devnet for testing)
RPC_URL = "https://api.mainnet-beta.solana.com"
# USDC mint on mainnet
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

# Rate limit settings
MAX_RETRIES = 3
RETRY_DELAY = 1.0  # seconds

# --- Helpers ---

def _rpc(method: str, params: list) -> dict:
    """Make a JSON-RPC call with retry on rate limit."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    
    for attempt in range(MAX_RETRIES):
        try:
            resp = httpx.post(RPC_URL, json=payload, timeout=30)
            if resp.status_code == 429:
                # Rate limited - wait and retry
                time.sleep(RETRY_DELAY * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429 and attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))
                continue
            raise
    
    # Final attempt
    resp = httpx.post(RPC_URL, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def get_sol_balance(pubkey: str) -> float | None:
    """Get SOL balance for a pubkey (in SOL). Returns None on error."""
    try:
        result = _rpc("getBalance", [pubkey, {"commitment": "confirmed"}])
        lamports = result.get("result", {}).get("value", 0)
        return lamports / 1e9
    except Exception:
        return None


def get_usdc_balance(pubkey: str) -> float | None:
    """Get USDC balance for a pubkey (in USDC, 6 decimals). Returns None on error."""
    try:
        result = _rpc(
            "getTokenAccountsByOwner",
            [
                pubkey,
                {"mint": USDC_MINT},
                {"encoding": "jsonParsed", "commitment": "confirmed"},
            ],
        )
        accounts = result.get("result", {}).get("value", [])
        total = 0.0
        for acc in accounts:
            info = acc.get("account", {}).get("data", {}).get("parsed", {}).get("info", {})
            token_amount = info.get("tokenAmount", {})
            total += float(token_amount.get("uiAmount", 0) or 0)
        return total
    except Exception:
        return None


# --- Transfer helpers ---

def get_recent_blockhash() -> str:
    result = _rpc("getLatestBlockhash", [{"commitment": "finalized"}])
    return result["result"]["value"]["blockhash"]


def send_raw_transaction(signed_tx: bytes) -> str:
    """Send a signed transaction, return signature."""
    import base64 as b64
    encoded = b64.b64encode(signed_tx).decode()
    result = _rpc("sendTransaction", [encoded, {"encoding": "base64", "preflightCommitment": "confirmed"}])
    if "error" in result:
        raise RuntimeError(result["error"])
    return result["result"]


def transfer_sol(from_seed: bytes, from_pub: bytes, to_pubkey: str, amount_sol: float) -> str:
    """Transfer SOL. Returns tx signature."""
    from solders.keypair import Keypair
    from solders.pubkey import Pubkey
    from solders.system_program import transfer, TransferParams
    from solders.transaction import Transaction
    from solders.message import Message

    kp = Keypair.from_seed(from_seed)
    to_pk = Pubkey.from_string(to_pubkey)
    lamports = int(amount_sol * 1e9)
    blockhash_str = get_recent_blockhash()
    from solders.hash import Hash
    blockhash = Hash.from_string(blockhash_str)

    ix = transfer(TransferParams(from_pubkey=kp.pubkey(), to_pubkey=to_pk, lamports=lamports))
    msg = Message.new_with_blockhash([ix], kp.pubkey(), blockhash)
    tx = Transaction.new_unsigned(msg)
    tx.sign([kp], blockhash)
    raw = bytes(tx)
    return send_raw_transaction(raw)


def transfer_usdc(from_seed: bytes, from_pub: bytes, to_pubkey: str, amount_usdc: float) -> str:
    """Transfer USDC (SPL token). Returns tx signature."""
    from solders.keypair import Keypair
    from solders.pubkey import Pubkey
    from solders.transaction import Transaction
    from solders.message import Message
    from solders.hash import Hash
    from spl.token.instructions import transfer_checked, TransferCheckedParams
    from spl.token.constants import TOKEN_PROGRAM_ID

    kp = Keypair.from_seed(from_seed)
    owner = kp.pubkey()
    to_pk = Pubkey.from_string(to_pubkey)
    mint = Pubkey.from_string(USDC_MINT)

    # Derive ATAs
    from spl.token.instructions import get_associated_token_address
    src_ata = get_associated_token_address(owner, mint)
    dest_ata = get_associated_token_address(to_pk, mint)

    amount_raw = int(amount_usdc * 1e6)
    blockhash_str = get_recent_blockhash()
    blockhash = Hash.from_string(blockhash_str)

    ix = transfer_checked(
        TransferCheckedParams(
            program_id=TOKEN_PROGRAM_ID,
            source=src_ata,
            mint=mint,
            dest=dest_ata,
            owner=owner,
            amount=amount_raw,
            decimals=6,
        )
    )
    msg = Message.new_with_blockhash([ix], owner, blockhash)
    tx = Transaction.new_unsigned(msg)
    tx.sign([kp], blockhash)
    raw = bytes(tx)
    return send_raw_transaction(raw)

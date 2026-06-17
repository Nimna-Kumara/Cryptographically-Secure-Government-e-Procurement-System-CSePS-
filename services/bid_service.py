"""
services/bid_service.py
Core bid lifecycle:
  submit_bid()   — encrypt + sign + hash + store
  verify_bid()   — verify signature and ledger hash
  reveal_bids()  — decrypt after deadline using threshold key
"""

import json
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from crypto.ecc_keys import load_private_key, load_public_key
from crypto.encryption import encrypt_bid, decrypt_bid
from crypto.signatures import sign_data, verify_signature
from crypto.threshold import reconstruct_secret, hex_to_share
from models.bid import BidModel
from models.user import UserModel
from models.procurement import ProcurementModel
from models.ledger import LedgerModel
from models.master_key import MasterKeyModel, EvaluatorShareModel
from utils.hashing import sha256_hex, hash_bid_payload
from utils.timestamp import utc_now, is_deadline_passed
from config import THRESHOLD_K


# ── Helper: encrypt plaintext under master AES key ───────────────────────────

def _master_encrypt(plaintext: bytes, master_key_hex: str) -> str:
    """AES-GCM encrypt using master key. Returns hex-encoded iv:ct."""
    key = bytes.fromhex(master_key_hex)
    iv  = os.urandom(12)
    ct  = AESGCM(key).encrypt(iv, plaintext, None)
    return iv.hex() + ":" + ct.hex()


def _master_decrypt(blob: str, master_key_hex: str) -> bytes:
    """AES-GCM decrypt using master key. blob = iv_hex:ct_hex."""
    key = bytes.fromhex(master_key_hex)
    iv_hex, ct_hex = blob.split(":", 1)
    iv = bytes.fromhex(iv_hex)
    ct = bytes.fromhex(ct_hex)
    return AESGCM(key).decrypt(iv, ct, None)


# ── Submit Bid ────────────────────────────────────────────────────────────────

def submit_bid(bidder_username: str, procurement_id: int,
               amount: float, details: str) -> dict:
    """
    Submit an encrypted and signed bid.

    Steps:
      1. Validate procurement is open and deadline not passed.
      2. Build plaintext JSON payload.
      3. ECIES-encrypt under the procurement's master AES key (stored for reveal).
      4. Also encrypt under bidder's own public key (for self-verification demo).
      5. ECDSA-sign the ciphertext + timestamp.
      6. SHA-256 hash the canonical bid record.
      7. Append to tamper-evident ledger.
      8. Store bid in DB.
    """
    # Fetch entities
    bidder = UserModel.get_by_username(bidder_username)
    if not bidder or bidder["role"] != "bidder":
        raise ValueError("Bidder not found or wrong role.")

    proc = ProcurementModel.get_by_id(procurement_id)
    if not proc:
        raise ValueError(f"Procurement #{procurement_id} not found.")
    if proc["status"] != "open":
        raise ValueError("Procurement is not open for bidding.")
    if is_deadline_passed(proc["deadline"]):
        raise ValueError("Bidding deadline has passed.")

    # Check duplicate
    if BidModel.get_by_bidder_and_procurement(bidder["id"], procurement_id):
        raise ValueError("You have already submitted a bid for this procurement.")

    # Build plaintext
    timestamp = utc_now()
    payload = json.dumps({
        "bidder":    bidder_username,
        "proc_id":   procurement_id,
        "amount":    amount,
        "details":   details,
        "timestamp": timestamp,
    }).encode()

    # Encrypt under bidder's public key (ECIES) — bidder can self-verify
    bidder_pub = load_public_key(bidder["public_key_pem"].encode())
    ecies_bundle = encrypt_bid(payload, bidder_pub)

    # Encrypt under master key — evaluators decrypt after deadline
    mk_record = MasterKeyModel.get_by_procurement(procurement_id)
    if not mk_record:
        raise RuntimeError("Master key not found for procurement.")
    master_encrypted = _master_encrypt(payload, mk_record["key_hex"])

    # Sign the ECIES ciphertext + timestamp with bidder's private key
    bidder_priv = load_private_key(bidder["private_key_pem"].encode())
    sign_input  = (ecies_bundle + timestamp).encode()
    signature   = sign_data(sign_input, bidder_priv)

    # Canonical hash of submission
    bid_hash = hash_bid_payload(ecies_bundle, signature, bidder_username, timestamp)

    # Store in DB
    bid_id = BidModel.create(
        procurement_id, bidder["id"],
        ecies_bundle, master_encrypted,
        signature, bid_hash
    )

    # Append to ledger
    entry_data = f"bid_submitted:{bid_id}:{bidder_username}:{procurement_id}:{timestamp}"
    entry_hash = sha256_hex(entry_data.encode())
    LedgerModel.append("bid_submitted", bid_id, entry_hash)

    return {
        "bid_id":    bid_id,
        "bid_hash":  bid_hash,
        "timestamp": timestamp,
        "message":   "Bid encrypted, signed, and recorded in ledger.",
    }


# ── Verify Bid ────────────────────────────────────────────────────────────────

def verify_bid(bid_id: int) -> dict:
    """
    Verify a bid's:
      1. ECDSA signature (non-repudiation).
      2. SHA-256 hash integrity.
      3. Presence and correctness in the ledger.
    Returns a detailed verification report.
    """
    bid = BidModel.get_by_id(bid_id)
    if not bid:
        raise ValueError(f"Bid #{bid_id} not found.")

    bidder = UserModel.get_by_id(bid["bidder_id"])
    bidder_pub = load_public_key(bidder["public_key_pem"].encode())

    # Re-derive sign input (same as during submission)
    sign_input = (bid["encrypted_payload"] + bid["submitted_at"]).encode()
    sig_ok = verify_signature(sign_input, bid["signature"], bidder_pub)

    # Recompute hash
    recomputed_hash = hash_bid_payload(
        bid["encrypted_payload"],
        bid["signature"],
        bidder["username"],
        bid["submitted_at"],
    )
    hash_ok = (recomputed_hash == bid["bid_hash"])

    # Check ledger
    entry_data = (
        f"bid_submitted:{bid_id}:{bidder['username']}:"
        f"{bid['procurement_id']}:{bid['submitted_at']}"
    )
    expected_entry_hash = sha256_hex(entry_data.encode())

    from models.ledger import LedgerModel as L
    with __import__("database.connection", fromlist=["db_cursor"]).db_cursor() as cur:
        cur.execute(
            "SELECT * FROM ledger WHERE event_type='bid_submitted' AND ref_id=?",
            (bid_id,)
        )
        ledger_row = cur.fetchone()

    ledger_ok = (
        ledger_row is not None and
        dict(ledger_row)["entry_hash"] == expected_entry_hash
    )

    return {
        "bid_id":         bid_id,
        "bidder":         bidder["username"],
        "signature_valid":  sig_ok,
        "hash_valid":       hash_ok,
        "in_ledger":        ledger_ok,
        "overall":          "✅ VERIFIED" if (sig_ok and hash_ok and ledger_ok) else "❌ FAILED",
    }


# ── Reveal Bids ───────────────────────────────────────────────────────────────

def reveal_bids(procurement_id: int, evaluator_username: str) -> list[dict]:
    """
    After deadline: evaluator triggers threshold reconstruction of master key,
    then decrypts all bids for the procurement.
    Requires at least THRESHOLD_K evaluator shares stored in DB.
    """
    evaluator = UserModel.get_by_username(evaluator_username)
    if not evaluator or evaluator["role"] != "evaluator":
        raise PermissionError("Only evaluators can reveal bids.")

    proc = ProcurementModel.get_by_id(procurement_id)
    if not proc:
        raise ValueError(f"Procurement #{procurement_id} not found.")

    if not is_deadline_passed(proc["deadline"]):
        raise PermissionError(
            f"Deadline not yet passed ({proc['deadline']}). "
            "Bids cannot be revealed before the deadline."
        )

    # Gather evaluator shares
    share_records = EvaluatorShareModel.get_shares_for_procurement(procurement_id)
    if len(share_records) < THRESHOLD_K:
        raise RuntimeError(
            f"Need {THRESHOLD_K} evaluator shares; only {len(share_records)} registered."
        )

    shares = [hex_to_share(r["share_value_hex"]) for r in share_records[:THRESHOLD_K]]
    master_key_bytes = reconstruct_secret(shares, 32)
    master_key_hex   = master_key_bytes.hex()

    # Sanity-check against stored key
    mk_record = MasterKeyModel.get_by_procurement(procurement_id)
    if mk_record and mk_record["key_hex"] != master_key_hex:
        raise RuntimeError("Reconstructed master key does not match stored key — share corruption!")

    # Decrypt all bids
    bids = BidModel.list_for_procurement(procurement_id)
    results = []
    for bid in bids:
        try:
            plaintext = _master_decrypt(bid["master_encrypted"], master_key_hex)
            data      = json.loads(plaintext.decode())

            BidModel.reveal(bid["id"], data["amount"], data["details"])

            # Ledger entry for reveal
            entry_data = f"bid_revealed:{bid['id']}:{evaluator_username}:{utc_now()}"
            LedgerModel.append("bid_revealed", bid["id"], sha256_hex(entry_data.encode()))

            results.append({
                "bid_id":  bid["id"],
                "bidder":  data["bidder"],
                "amount":  data["amount"],
                "details": data["details"],
                "status":  "decrypted",
            })
        except Exception as e:
            results.append({"bid_id": bid["id"], "status": f"error: {e}"})

    ProcurementModel.update_status(procurement_id, "revealed")
    return results

"""
utils/hashing.py
SHA-256 hashing utilities for bid integrity and ledger chaining.
"""

import hashlib
import json


def sha256_hex(data: bytes) -> str:
    """Return hex-encoded SHA-256 digest of data."""
    return hashlib.sha256(data).hexdigest()


def hash_bid_payload(encrypted_bid: str, signature: str, bidder_id: str, timestamp: str) -> str:
    """
    Canonical hash of a bid submission for ledger storage.
    Deterministic: same inputs always produce the same hash.
    """
    canonical = json.dumps({
        "bidder_id":     bidder_id,
        "timestamp":     timestamp,
        "signature":     signature,
        "encrypted_bid": encrypted_bid,
    }, sort_keys=True)
    return sha256_hex(canonical.encode())


def hash_ledger_entry(prev_hash: str, entry_hash: str, seq: int) -> str:
    """
    Chain ledger entries: each entry hash depends on the previous,
    making the log tamper-evident (blockchain-style).
    """
    data = f"{seq}:{prev_hash}:{entry_hash}"
    return sha256_hex(data.encode())

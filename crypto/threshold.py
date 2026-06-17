"""
crypto/threshold.py
Simplified Shamir's Secret Sharing (k-of-n) over GF(2^8) applied to AES session keys.

For the project, we simulate threshold decryption:
  - The system-wide "master decryption key" (a 32-byte AES key) is split into n shares.
  - Any k shares can reconstruct the master key.
  - Evaluators each hold one share.
  - Bids are ALSO encrypted under this master key (in addition to the per-bidder ECIES).
  - Only after deadline, when k evaluators submit their shares, can the master key be rebuilt.

Implementation uses integer polynomial arithmetic over a large prime field (simplified).
"""

import os
import secrets
import hashlib
from functools import reduce


# ── Prime field (large safe prime for Shamir) ─────────────────────────────────
_PRIME = 2**256 + 297   # Large prime > 2^256, fits any 32-byte secret


def _mod_inverse(a: int, p: int) -> int:
    """Extended Euclidean mod inverse."""
    g, x, _ = _extended_gcd(a, p)
    if g != 1:
        raise ValueError("No inverse exists")
    return x % p


def _extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    if a == 0:
        return b, 0, 1
    g, x1, y1 = _extended_gcd(b % a, a)
    return g, y1 - (b // a) * x1, x1


def _poly_eval(coeffs: list[int], x: int, p: int) -> int:
    """Evaluate polynomial with given coefficients at x (mod p)."""
    result = 0
    for coeff in reversed(coeffs):
        result = (result * x + coeff) % p
    return result


def split_secret(secret: bytes, k: int, n: int) -> list[tuple[int, int]]:
    """
    Split a secret (bytes) into n shares; any k shares can reconstruct.
    Returns list of (x, y) tuples.
    """
    secret_int = int.from_bytes(secret, "big")
    if secret_int >= _PRIME:
        raise ValueError("Secret too large for prime field")

    # Random polynomial of degree k-1 with secret as constant term
    coeffs = [secret_int] + [secrets.randbelow(_PRIME) for _ in range(k - 1)]

    shares = []
    for x in range(1, n + 1):
        y = _poly_eval(coeffs, x, _PRIME)
        shares.append((x, y))
    return shares


def reconstruct_secret(shares: list[tuple[int, int]], secret_len: int) -> bytes:
    """
    Reconstruct secret from k (or more) shares using Lagrange interpolation.
    secret_len: expected byte length of the original secret.
    """
    p = _PRIME
    x_s = [s[0] for s in shares]
    y_s = [s[1] for s in shares]

    secret_int = 0
    for i, (xi, yi) in enumerate(zip(x_s, y_s)):
        num = 1
        den = 1
        for j, xj in enumerate(x_s):
            if i != j:
                num = (num * (-xj)) % p
                den = (den * (xi - xj)) % p
        lagrange = (yi * num % p * _mod_inverse(den, p)) % p
        secret_int = (secret_int + lagrange) % p

    return secret_int.to_bytes(secret_len, "big")


def share_to_hex(share: tuple[int, int]) -> str:
    return f"{share[0]}:{share[1]:x}"


def hex_to_share(s: str) -> tuple[int, int]:
    x_str, y_str = s.split(":", 1)
    return int(x_str), int(y_str, 16)

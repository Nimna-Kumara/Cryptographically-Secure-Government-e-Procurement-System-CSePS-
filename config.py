"""
config.py — Application-wide configuration for CSePS.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "cseps.db")

# ECC curve (NIST P-256)
ECC_CURVE = "secp256r1"
AES_TAG_LEN = 16
HKDF_INFO_ENC = b"cseps-encryption-key"

# Threshold decryption: k-of-n evaluator shares needed
THRESHOLD_K = 2
THRESHOLD_N = 3

# Ledger
LEDGER_HASH_ALGO = "sha256"

DATE_FMT = "%Y-%m-%d %H:%M:%S UTC"

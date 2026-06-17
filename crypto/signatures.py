"""
crypto/signatures.py
ECDSA digital signatures using SHA-256 + P-256.
Provides non-repudiation: a bid is signed with the bidder's private key
and anyone can verify with the bidder's public key.
"""

import base64

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature


def sign_data(data: bytes, private_key: ec.EllipticCurvePrivateKey) -> str:
    """
    Sign arbitrary bytes with the bidder's ECC private key.
    Returns base64-encoded DER signature string.
    """
    signature = private_key.sign(data, ec.ECDSA(hashes.SHA256()))
    return base64.b64encode(signature).decode()


def verify_signature(data: bytes,
                     signature_b64: str,
                     public_key: ec.EllipticCurvePublicKey) -> bool:
    """
    Verify a base64-encoded ECDSA signature against data and public key.
    Returns True if valid, False otherwise.
    """
    try:
        sig_bytes = base64.b64decode(signature_b64)
        public_key.verify(sig_bytes, data, ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, Exception):
        return False

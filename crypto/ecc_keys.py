"""
crypto/ecc_keys.py
ECC key pair generation, serialization, and loading.
Uses NIST P-256 (secp256r1) curve.
"""

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend


def generate_key_pair() -> tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Generate a new ECC P-256 key pair."""
    private_key = ec.generate_private_key(ec.SECP256R1(), default_backend())
    public_key  = private_key.public_key()
    return private_key, public_key


def private_key_to_pem(private_key: ec.EllipticCurvePrivateKey,
                        password: bytes | None = None) -> bytes:
    """Serialize private key to PEM (optionally password-protected)."""
    enc = (
        serialization.BestAvailableEncryption(password)
        if password
        else serialization.NoEncryption()
    )
    return private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=enc,
    )


def public_key_to_pem(public_key: ec.EllipticCurvePublicKey) -> bytes:
    """Serialize public key to PEM."""
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )


def load_private_key(pem: bytes, password: bytes | None = None) -> ec.EllipticCurvePrivateKey:
    """Load ECC private key from PEM bytes."""
    return serialization.load_pem_private_key(pem, password=password, backend=default_backend())


def load_public_key(pem: bytes) -> ec.EllipticCurvePublicKey:
    """Load ECC public key from PEM bytes."""
    return serialization.load_pem_public_key(pem, backend=default_backend())


def public_key_to_hex(public_key: ec.EllipticCurvePublicKey) -> str:
    """Return compressed-point hex for display / storage as short fingerprint."""
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.CompressedPoint,
    )
    return raw.hex()

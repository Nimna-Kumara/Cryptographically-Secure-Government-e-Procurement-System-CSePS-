"""
crypto/encryption.py
ECIES-style hybrid encryption:
  1. Generate ephemeral ECC key pair.
  2. ECDH between ephemeral private key and recipient's public key → shared secret.
  3. HKDF to derive 256-bit AES key.
  4. AES-GCM encrypt the plaintext.

Ciphertext bundle (all base64-encoded in a dict):
  ephemeral_pub  : compressed-point hex of the ephemeral public key
  iv             : 12-byte GCM nonce
  ciphertext     : encrypted payload
  tag            : 16-byte GCM auth tag
"""

import os
import json
import base64

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend

from config import HKDF_INFO_ENC


def _ecdh_shared_secret(private_key: ec.EllipticCurvePrivateKey,
                         peer_public_key: ec.EllipticCurvePublicKey) -> bytes:
    return private_key.exchange(ec.ECDH(), peer_public_key)


def _derive_aes_key(shared_secret: bytes, salt: bytes | None = None) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=HKDF_INFO_ENC,
        backend=default_backend(),
    )
    return hkdf.derive(shared_secret)


def encrypt_bid(plaintext: bytes,
                recipient_pub: ec.EllipticCurvePublicKey) -> str:
    """
    Encrypt plaintext for recipient_pub using ECIES.
    Returns a JSON string (the 'ciphertext bundle').
    """
    # Ephemeral key pair
    eph_priv = ec.generate_private_key(ec.SECP256R1(), default_backend())
    eph_pub  = eph_priv.public_key()

    # ECDH
    shared = _ecdh_shared_secret(eph_priv, recipient_pub)

    # Derive AES key (use ephemeral pub bytes as salt for domain separation)
    salt = eph_pub.public_bytes(serialization.Encoding.X962,
                                serialization.PublicFormat.CompressedPoint)
    aes_key = _derive_aes_key(shared, salt=salt)

    # AES-GCM encrypt
    iv = os.urandom(12)
    aesgcm = AESGCM(aes_key)
    ct = aesgcm.encrypt(iv, plaintext, None)   # ct includes tag at end

    bundle = {
        "ephemeral_pub": salt.hex(),           # compressed point = salt used above
        "iv":            base64.b64encode(iv).decode(),
        "ciphertext":    base64.b64encode(ct[:-16]).decode(),
        "tag":           base64.b64encode(ct[-16:]).decode(),
    }
    return json.dumps(bundle)


def decrypt_bid(bundle_json: str,
                recipient_priv: ec.EllipticCurvePrivateKey) -> bytes:
    """
    Decrypt an ECIES bundle using the recipient's private key.
    """
    bundle = json.loads(bundle_json)

    # Reconstruct ephemeral public key from compressed point
    eph_pub_bytes = bytes.fromhex(bundle["ephemeral_pub"])
    eph_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), eph_pub_bytes)

    # ECDH
    shared = _ecdh_shared_secret(recipient_priv, eph_pub)

    # Re-derive AES key using same salt
    aes_key = _derive_aes_key(shared, salt=eph_pub_bytes)

    # AES-GCM decrypt
    iv = base64.b64decode(bundle["iv"])
    ct = base64.b64decode(bundle["ciphertext"])
    tag = base64.b64decode(bundle["tag"])

    aesgcm = AESGCM(aes_key)
    plaintext = aesgcm.decrypt(iv, ct + tag, None)
    return plaintext

"""
services/user_service.py
Handles user registration: generates ECC key pair, stores in DB.
"""

from crypto.ecc_keys import (
    generate_key_pair,
    private_key_to_pem,
    public_key_to_pem,
    public_key_to_hex,
)
from models.user import UserModel


def register_user(username: str, role: str) -> dict:
    """
    Register a new user with a freshly generated ECC key pair.
    Returns the user record including key fingerprint.
    """
    # Validate role
    if role not in ("bidder", "evaluator", "admin"):
        raise ValueError(f"Invalid role '{role}'. Must be bidder, evaluator, or admin.")

    # Check duplicate
    if UserModel.get_by_username(username):
        raise ValueError(f"Username '{username}' already exists.")

    # Generate ECC key pair
    priv, pub = generate_key_pair()
    priv_pem = private_key_to_pem(priv).decode()
    pub_pem  = public_key_to_pem(pub).decode()

    user_id = UserModel.create(username, role, pub_pem, priv_pem)

    return {
        "id":          user_id,
        "username":    username,
        "role":        role,
        "fingerprint": public_key_to_hex(pub)[:16] + "…",
    }


def get_user(username: str) -> dict:
    user = UserModel.get_by_username(username)
    if not user:
        raise ValueError(f"User '{username}' not found.")
    return user

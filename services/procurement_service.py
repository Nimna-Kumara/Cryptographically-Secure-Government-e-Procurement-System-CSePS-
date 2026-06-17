"""
services/procurement_service.py
Admin creates procurements; generates a master session key and distributes shares.
"""

import os

from config import THRESHOLD_K, THRESHOLD_N
from crypto.threshold import split_secret, share_to_hex
from models.procurement import ProcurementModel
from models.master_key import MasterKeyModel, EvaluatorShareModel
from models.user import UserModel
from models.ledger import LedgerModel
from utils.hashing import sha256_hex
from utils.timestamp import utc_now


def create_procurement(title: str, description: str,
                       deadline: str, admin_username: str) -> dict:
    """
    Create a new procurement project.
    Generates a 32-byte master AES key, splits it with Shamir (k-of-n),
    and assigns shares to evaluators in round-robin order.
    """
    admin = UserModel.get_by_username(admin_username)
    if not admin or admin["role"] != "admin":
        raise PermissionError("Only admins can create procurements.")

    proc_id = ProcurementModel.create(title, description, deadline, admin["id"])

    # Generate master AES-256 session key
    master_key = os.urandom(32)
    MasterKeyModel.create(proc_id, master_key.hex())

    # Split into shares for evaluators
    evaluators = UserModel.list_by_role("evaluator")
    n = min(THRESHOLD_N, len(evaluators)) if evaluators else THRESHOLD_N
    k = min(THRESHOLD_K, n)

    shares = split_secret(master_key, k, n)

    for i, (evaluator, share) in enumerate(zip(evaluators, shares)):
        EvaluatorShareModel.save_share(
            proc_id,
            evaluator["id"],
            share[0],          # Shamir x index
            share_to_hex(share)
        )

    # Log to ledger
    entry_data = f"procurement_created:{proc_id}:{title}:{utc_now()}"
    entry_hash = sha256_hex(entry_data.encode())
    LedgerModel.append("procurement_created", proc_id, entry_hash)

    return {
        "procurement_id": proc_id,
        "title":          title,
        "deadline":       deadline,
        "shares_issued":  n,
        "threshold":      k,
    }


def list_procurements() -> list[dict]:
    return ProcurementModel.list_all()


def get_procurement(proc_id: int) -> dict:
    p = ProcurementModel.get_by_id(proc_id)
    if not p:
        raise ValueError(f"Procurement #{proc_id} not found.")
    return p

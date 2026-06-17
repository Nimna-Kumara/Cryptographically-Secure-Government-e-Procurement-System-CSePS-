"""
services/ledger_service.py
Ledger display and verification.
"""

from models.ledger import LedgerModel
from utils.timestamp import format_display


def get_full_ledger() -> list[dict]:
    return LedgerModel.list_all()


def verify_ledger_integrity() -> tuple[bool, str]:
    return LedgerModel.verify_chain()


def format_ledger_row(row: dict) -> str:
    ts = format_display(row["timestamp"])
    return (
        f"  [{row['seq']:>4}] {ts}  {row['event_type']:<25} "
        f"ref={row['ref_id']}  hash={row['entry_hash'][:12]}…"
    )

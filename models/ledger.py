"""
models/ledger.py
Data access layer for the tamper-evident `ledger` table.
"""

from database.connection import db_cursor
from utils.timestamp import utc_now
from utils.hashing import hash_ledger_entry


class LedgerModel:

    @staticmethod
    def _next_seq() -> int:
        with db_cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(seq),0) + 1 AS ns FROM ledger")
            return cur.fetchone()["ns"]

    @staticmethod
    def _last_chain_hash() -> str:
        with db_cursor() as cur:
            cur.execute("SELECT chain_hash FROM ledger ORDER BY seq DESC LIMIT 1")
            row = cur.fetchone()
            return row["chain_hash"] if row else "0" * 64   # genesis

    @staticmethod
    def append(event_type: str, ref_id: int, entry_hash: str) -> int:
        seq        = LedgerModel._next_seq()
        prev_chain = LedgerModel._last_chain_hash()
        chain_hash = hash_ledger_entry(prev_chain, entry_hash, seq)
        ts         = utc_now()

        sql = """
            INSERT INTO ledger (seq, event_type, ref_id, entry_hash, chain_hash, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        with db_cursor() as cur:
            cur.execute(sql, (seq, event_type, ref_id, entry_hash, chain_hash, ts))
            return cur.lastrowid

    @staticmethod
    def list_all() -> list[dict]:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM ledger ORDER BY seq")
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def verify_chain() -> tuple[bool, str]:
        """
        Walk the entire ledger and verify hash chain integrity.
        Returns (True, "OK") or (False, "error message").
        """
        entries = LedgerModel.list_all()
        if not entries:
            return True, "Ledger is empty."

        prev_chain = "0" * 64
        for entry in entries:
            expected = hash_ledger_entry(prev_chain, entry["entry_hash"], entry["seq"])
            if expected != entry["chain_hash"]:
                return False, (
                    f"Chain broken at seq={entry['seq']}! "
                    f"Expected {expected[:16]}… got {entry['chain_hash'][:16]}…"
                )
            prev_chain = entry["chain_hash"]
        return True, f"All {len(entries)} entries verified. Chain intact."

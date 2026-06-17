"""
models/master_key.py
Data access layer for master_keys and evaluator_shares tables.
"""

from database.connection import db_cursor
from utils.timestamp import utc_now


class MasterKeyModel:

    @staticmethod
    def create(procurement_id: int, key_hex: str) -> int:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO master_keys (procurement_id, key_hex, created_at) VALUES (?,?,?)",
                (procurement_id, key_hex, utc_now())
            )
            return cur.lastrowid

    @staticmethod
    def get_by_procurement(proc_id: int) -> dict | None:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM master_keys WHERE procurement_id=?", (proc_id,))
            row = cur.fetchone()
            return dict(row) if row else None


class EvaluatorShareModel:

    @staticmethod
    def save_share(procurement_id: int, evaluator_id: int,
                   share_index: int, share_value_hex: str) -> int:
        with db_cursor() as cur:
            cur.execute("""
                INSERT INTO evaluator_shares
                  (procurement_id, evaluator_id, share_index, share_value_hex, submitted_at)
                VALUES (?,?,?,?,?)
            """, (procurement_id, evaluator_id, share_index, share_value_hex, utc_now()))
            return cur.lastrowid

    @staticmethod
    def get_shares_for_procurement(proc_id: int) -> list[dict]:
        with db_cursor() as cur:
            cur.execute(
                "SELECT * FROM evaluator_shares WHERE procurement_id=? ORDER BY share_index",
                (proc_id,)
            )
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def has_share(proc_id: int, evaluator_id: int) -> bool:
        with db_cursor() as cur:
            cur.execute(
                "SELECT 1 FROM evaluator_shares WHERE procurement_id=? AND evaluator_id=?",
                (proc_id, evaluator_id)
            )
            return cur.fetchone() is not None

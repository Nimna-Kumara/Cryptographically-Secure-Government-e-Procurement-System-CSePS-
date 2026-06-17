"""
models/bid.py
Data access layer for the `bids` table.
"""

from database.connection import db_cursor
from utils.timestamp import utc_now


class BidModel:

    @staticmethod
    def create(procurement_id: int, bidder_id: int,
               encrypted_payload: str, master_encrypted: str,
               signature: str, bid_hash: str) -> int:
        sql = """
            INSERT INTO bids
              (procurement_id, bidder_id, encrypted_payload, master_encrypted,
               signature, bid_hash, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        with db_cursor() as cur:
            cur.execute(sql, (
                procurement_id, bidder_id, encrypted_payload, master_encrypted,
                signature, bid_hash, utc_now()
            ))
            return cur.lastrowid

    @staticmethod
    def get_by_id(bid_id: int) -> dict | None:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM bids WHERE id = ?", (bid_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def list_for_procurement(proc_id: int) -> list[dict]:
        with db_cursor() as cur:
            cur.execute(
                "SELECT * FROM bids WHERE procurement_id = ? ORDER BY submitted_at",
                (proc_id,)
            )
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def get_by_bidder_and_procurement(bidder_id: int, proc_id: int) -> dict | None:
        with db_cursor() as cur:
            cur.execute(
                "SELECT * FROM bids WHERE bidder_id=? AND procurement_id=?",
                (bidder_id, proc_id)
            )
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def reveal(bid_id: int, amount: float, details: str):
        with db_cursor() as cur:
            cur.execute(
                "UPDATE bids SET decrypted_amount=?, decrypted_details=? WHERE id=?",
                (amount, details, bid_id)
            )

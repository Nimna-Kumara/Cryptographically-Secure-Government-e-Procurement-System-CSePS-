"""
models/procurement.py
Data access layer for the `procurements` table.
"""

from database.connection import db_cursor
from utils.timestamp import utc_now


class ProcurementModel:

    @staticmethod
    def create(title: str, description: str, deadline: str, created_by: int) -> int:
        sql = """
            INSERT INTO procurements (title, description, deadline, created_by, status, created_at)
            VALUES (?, ?, ?, ?, 'open', ?)
        """
        with db_cursor() as cur:
            cur.execute(sql, (title, description, deadline, created_by, utc_now()))
            return cur.lastrowid

    @staticmethod
    def get_by_id(proc_id: int) -> dict | None:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM procurements WHERE id = ?", (proc_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def list_all() -> list[dict]:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM procurements ORDER BY id")
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def update_status(proc_id: int, status: str):
        with db_cursor() as cur:
            cur.execute("UPDATE procurements SET status = ? WHERE id = ?", (status, proc_id))

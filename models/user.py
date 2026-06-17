"""
models/user.py
Data access layer for the `users` table.
"""

from database.connection import db_cursor
from utils.timestamp import utc_now


class UserModel:

    @staticmethod
    def create(username: str, role: str,
               public_key_pem: str, private_key_pem: str) -> int:
        """Insert a new user; return new row id."""
        sql = """
            INSERT INTO users (username, role, public_key_pem, private_key_pem, created_at)
            VALUES (?, ?, ?, ?, ?)
        """
        with db_cursor() as cur:
            cur.execute(sql, (username, role, public_key_pem, private_key_pem, utc_now()))
            return cur.lastrowid

    @staticmethod
    def get_by_id(user_id: int) -> dict | None:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_by_username(username: str) -> dict | None:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cur.fetchone()
            return dict(row) if row else None

    @staticmethod
    def list_by_role(role: str) -> list[dict]:
        with db_cursor() as cur:
            cur.execute("SELECT * FROM users WHERE role = ? ORDER BY id", (role,))
            return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def list_all() -> list[dict]:
        with db_cursor() as cur:
            cur.execute("SELECT id, username, role, created_at FROM users ORDER BY id")
            return [dict(r) for r in cur.fetchall()]

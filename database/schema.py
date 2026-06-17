"""
database/schema.py
Creates all database tables on first run.

Tables:
  users            - bidders and evaluators
  procurements     - procurement projects with deadlines
  bids             - encrypted + signed bid submissions
  ledger           - tamper-evident hash chain log
  evaluator_shares - threshold decryption key shares per evaluator
  master_keys      - encrypted master session key per procurement
"""

from database.connection import db_cursor

SCHEMA_SQL = """
-- ── Users ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT    NOT NULL UNIQUE,
    role            TEXT    NOT NULL CHECK(role IN ('bidder','evaluator','admin')),
    public_key_pem  TEXT    NOT NULL,         -- ECC public key (PEM)
    private_key_pem TEXT    NOT NULL,         -- ECC private key (PEM) — stored for demo
    created_at      TEXT    NOT NULL
);

-- ── Procurements ───────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS procurements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    description     TEXT,
    deadline        TEXT    NOT NULL,         -- ISO-8601 UTC
    created_by      INTEGER NOT NULL REFERENCES users(id),
    status          TEXT    NOT NULL DEFAULT 'open'
                             CHECK(status IN ('open','closed','revealed')),
    created_at      TEXT    NOT NULL
);

-- ── Bids ───────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS bids (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    procurement_id      INTEGER NOT NULL REFERENCES procurements(id),
    bidder_id           INTEGER NOT NULL REFERENCES users(id),
    encrypted_payload   TEXT    NOT NULL,     -- ECIES JSON bundle
    master_encrypted    TEXT    NOT NULL,     -- payload re-encrypted under master key
    signature           TEXT    NOT NULL,     -- ECDSA sig over (encrypted_payload + timestamp)
    bid_hash            TEXT    NOT NULL,     -- SHA-256 of canonical bid data
    submitted_at        TEXT    NOT NULL,
    decrypted_amount    REAL,                 -- filled after reveal
    decrypted_details   TEXT,                 -- filled after reveal
    UNIQUE(procurement_id, bidder_id)         -- one bid per bidder per procurement
);

-- ── Ledger (tamper-evident hash chain) ────────────────────────────────────
CREATE TABLE IF NOT EXISTS ledger (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    seq             INTEGER NOT NULL UNIQUE,
    event_type      TEXT    NOT NULL,         -- 'bid_submitted','bid_revealed','procurement_created', etc.
    ref_id          INTEGER,                  -- foreign id (bid id, procurement id, …)
    entry_hash      TEXT    NOT NULL,         -- SHA-256 of this event's data
    chain_hash      TEXT    NOT NULL,         -- hash(prev_chain_hash + entry_hash + seq)
    timestamp       TEXT    NOT NULL
);

-- ── Threshold key shares ──────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS evaluator_shares (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    procurement_id  INTEGER NOT NULL REFERENCES procurements(id),
    evaluator_id    INTEGER NOT NULL REFERENCES users(id),
    share_index     INTEGER NOT NULL,         -- Shamir share index (1..n)
    share_value_hex TEXT    NOT NULL,         -- hex-encoded share value
    submitted_at    TEXT    NOT NULL,
    UNIQUE(procurement_id, evaluator_id)
);

-- ── Master session key per procurement ───────────────────────────────────
CREATE TABLE IF NOT EXISTS master_keys (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    procurement_id  INTEGER NOT NULL UNIQUE REFERENCES procurements(id),
    key_hex         TEXT    NOT NULL,         -- 32-byte AES key in hex (stored for demo)
    created_at      TEXT    NOT NULL
);
"""


def create_tables():
    """Run all DDL statements to initialise the database."""
    with db_cursor() as cur:
        cur.executescript(SCHEMA_SQL)
    print("[DB] Schema initialised.")

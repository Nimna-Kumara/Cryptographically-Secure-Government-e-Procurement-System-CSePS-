"""
utils/timestamp.py
Trusted timestamp utilities.
All timestamps are UTC ISO-8601 strings for portability.
"""

from datetime import datetime, timezone


def utc_now() -> str:
    """Return current UTC time as ISO-8601 string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(ts: str) -> datetime:
    """
    Parse a UTC timestamp string into a datetime object.
    Accepts multiple formats:
      - Full ISO-8601 with Z:       2026-03-07T10:00:00Z
      - Full ISO-8601 without Z:    2026-03-07T10:00:00
      - Date only:                  2026-03-07
    """
    ts = ts.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(ts, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError(f"Unrecognised timestamp format: '{ts}'")


def is_deadline_passed(deadline_str: str) -> bool:
    """Return True if the procurement deadline has passed."""
    deadline = parse_utc(deadline_str)
    return datetime.now(timezone.utc) > deadline


def format_display(ts: str) -> str:
    """Human-friendly display of a UTC timestamp."""
    dt = parse_utc(ts)
    return dt.strftime("%Y-%m-%d %H:%M:%S UTC")

"""
main.py
CSePS — Cryptographically Secure Government e-Procurement System
Entry point: initialises the database and launches the CLI.

Usage:
    python main.py            # Interactive CLI
    python main.py --demo     # Run automated demo scenario
    python main.py --test     # Run unit + integration tests
"""

import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.schema import create_tables
from cli.display import header, section, ok, error, info, prompt, menu
from cli.login import login_screen


def bootstrap():
    """Initialise DB tables on first run."""
    create_tables()


def main_menu():
    """Top-level CLI menu."""
    while True:
        header("CSePS  |  Cryptographically Secure e-Procurement System")
        print("  CSC 4132 — ECC Implementation Project\n")
        choice = menu([
            "Login",
            "Quick-Register (demo convenience)",
            "Run Automated Demo",
            "Run Tests",
        ])
        if choice == "1":
            login_screen()
        elif choice == "2":
            _quick_register()
        elif choice == "3":
            run_demo()
        elif choice == "4":
            run_tests()
        elif choice == "0":
            print("\n  Goodbye!\n")
            sys.exit(0)


def _quick_register():
    """Convenience: register a new user without logging in."""
    from services.user_service import register_user
    section("Quick Register")
    username = prompt("Username")
    print("  Roles: admin / bidder / evaluator")
    role = prompt("Role")
    try:
        result = register_user(username, role)
        ok(f"Registered '{result['username']}' as {result['role']} (id={result['id']}).")
    except Exception as e:
        error(str(e))


def run_demo():
    """
    Automated end-to-end demonstration of the full procurement lifecycle:
    1. Register admin, evaluators, bidders.
    2. Admin creates a procurement (deadline 5 seconds from now).
    3. Bidders submit encrypted+signed bids.
    4. System blocks early reveal attempt.
    5. Wait for deadline, then evaluators reveal and decrypt all bids.
    6. Verify ledger integrity.
    """
    import time
    from datetime import datetime, timezone, timedelta

    from services.user_service import register_user
    from services.procurement_service import create_procurement
    from services.bid_service import submit_bid, verify_bid, reveal_bids
    from services.ledger_service import verify_ledger_integrity
    from models.procurement import ProcurementModel
    from database.connection import db_cursor

    section("AUTOMATED DEMO — Full Procurement Lifecycle")

    # ── Register users ────────────────────────────────────────────────────────
    print("\n  [1/6] Registering users …")
    users_to_create = [
        ("demo_admin",  "admin"),
        ("demo_eval1",  "evaluator"),
        ("demo_eval2",  "evaluator"),
        ("demo_eval3",  "evaluator"),
        ("demo_bidder1","bidder"),
        ("demo_bidder2","bidder"),
        ("demo_bidder3","bidder"),
    ]
    for uname, role in users_to_create:
        try:
            r = register_user(uname, role)
            ok(f"  Registered {role}: {uname}")
        except ValueError:
            info(f"  {uname} already exists — skipping.")

    # ── Create procurement ────────────────────────────────────────────────────
    print("\n  [2/6] Creating procurement with 8-second deadline …")
    deadline = (datetime.now(timezone.utc) + timedelta(seconds=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
    proc = create_procurement(
        "Demo: Solar Panel Installation",
        "Supply and install 500kW solar panels at government buildings.",
        deadline,
        "demo_admin"
    )
    pid = proc["procurement_id"]
    ok(f"  Procurement #{pid} created. Deadline: {deadline}")

    # ── Submit bids ───────────────────────────────────────────────────────────
    print("\n  [3/6] Bidders submitting encrypted + signed bids …")
    bids_data = [
        ("demo_bidder1", 45_000_000, "SunPower panels, 25yr warranty, 12-month install"),
        ("demo_bidder2", 38_500_000, "Canadian Solar, Tier-1 panels, 18-month install"),
        ("demo_bidder3", 42_000_000, "LONGi Solar, bifacial technology, 15-month install"),
    ]
    bid_ids = []
    for bidder, amount, details in bids_data:
        r = submit_bid(bidder, pid, amount, details)
        bid_ids.append(r["bid_id"])
        ok(f"  Bid #{r['bid_id']} from {bidder}: LKR {amount:,.0f}  hash={r['bid_hash'][:16]}…")

    # ── Verify a bid ──────────────────────────────────────────────────────────
    print("\n  [4/6] Verifying bid integrity …")
    report = verify_bid(bid_ids[0])
    print(f"  Bid #{report['bid_id']}  signature={report['signature_valid']}  "
          f"hash={report['hash_valid']}  ledger={report['in_ledger']}  → {report['overall']}")

    # ── Attempt early reveal (must be blocked) ────────────────────────────────
    print("\n  [5/6] Attempting early reveal (should be blocked) …")
    try:
        reveal_bids(pid, "demo_eval1")
        error("  BUG: Early reveal was NOT blocked!")
    except PermissionError as e:
        ok(f"  Early reveal correctly blocked: {e}")

    # ── Wait for deadline ─────────────────────────────────────────────────────
    print("\n  ⏳  Waiting for bidding deadline to pass (≤10 seconds) …")
    while True:
        remaining = (
            datetime.strptime(deadline, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            - datetime.now(timezone.utc)
        ).total_seconds()
        if remaining <= 0:
            break
        print(f"    {remaining:.1f}s remaining…", end="\r")
        time.sleep(0.5)
    print()

    # ── Reveal bids ───────────────────────────────────────────────────────────
    print("\n  [6/6] Evaluator reveals and decrypts all bids …")
    results = reveal_bids(pid, "demo_eval1")
    ok(f"  {len(results)} bid(s) decrypted:")
    for r in results:
        print(f"    Bid #{r['bid_id']}  {r['bidder']:<15}  LKR {r['amount']:>15,.2f}  {r['details'][:40]}")

    # ── Winner ────────────────────────────────────────────────────────────────
    winner = min(results, key=lambda x: x["amount"])
    section(f"WINNER: {winner['bidder']}  —  LKR {winner['amount']:,.2f}")

    # ── Ledger ────────────────────────────────────────────────────────────────
    ok_flag, msg = verify_ledger_integrity()
    (ok if ok_flag else error)(f"Ledger integrity: {msg}")

    print()


def run_tests():
    """Discover and run all unit + integration tests."""
    import unittest
    section("Running Test Suite")
    loader = unittest.TestLoader()
    suite  = loader.discover(
        start_dir=os.path.join(os.path.dirname(__file__), "tests"),
        pattern="test_*.py"
    )
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        ok("All tests passed.")
    else:
        error(f"{len(result.failures)} failure(s), {len(result.errors)} error(s).")


if __name__ == "__main__":
    bootstrap()

    if "--demo" in sys.argv:
        run_demo()
    elif "--test" in sys.argv:
        run_tests()
    else:
        main_menu()

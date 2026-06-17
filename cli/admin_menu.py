"""
cli/admin_menu.py
Admin CLI actions: create procurements, list users, view ledger.
"""

from services.procurement_service import create_procurement, list_procurements
from services.user_service import register_user
from services.ledger_service import get_full_ledger, verify_ledger_integrity, format_ledger_row
from models.user import UserModel
from cli.display import header, section, ok, error, info, warn, prompt, menu, table
from utils.timestamp import format_display


def admin_menu(username: str):
    while True:
        header(f"ADMIN PANEL — {username}")
        choice = menu([
            "Create Procurement",
            "List All Procurements",
            "Register New User",
            "List All Users",
            "View Ledger",
            "Verify Ledger Integrity",
        ])
        if choice == "1":
            _create_procurement(username)
        elif choice == "2":
            _list_procurements()
        elif choice == "3":
            _register_user()
        elif choice == "4":
            _list_users()
        elif choice == "5":
            _view_ledger()
        elif choice == "6":
            _verify_ledger()
        elif choice == "0":
            break


def _create_procurement(admin_username: str):
    section("Create Procurement")
    title       = prompt("Title")
    description = prompt("Description")
    deadline    = prompt("Deadline (YYYY-MM-DDTHH:MM:SSZ, UTC)")
    try:
        result = create_procurement(title, description, deadline, admin_username)
        ok(f"Procurement #{result['procurement_id']} created.")
        info(f"Deadline   : {deadline}")
        info(f"Master key split into {result['shares_issued']} shares "
             f"(threshold k={result['threshold']}).")
    except Exception as e:
        error(str(e))


def _list_procurements():
    section("All Procurements")
    procs = list_procurements()
    if not procs:
        info("No procurements yet.")
        return
    for p in procs:
        print(f"  #{p['id']:>3}  {p['title']:<35}  status={p['status']}  "
              f"deadline={format_display(p['deadline'])}")


def _register_user():
    section("Register User")
    username = prompt("Username")
    print("  Roles: bidder / evaluator / admin")
    role = prompt("Role")
    try:
        result = register_user(username, role)
        ok(f"User '{result['username']}' registered as {result['role']} (id={result['id']}).")
        info(f"Key fingerprint: {result['fingerprint']}")
    except Exception as e:
        error(str(e))


def _list_users():
    section("All Users")
    users = UserModel.list_all()
    table(users, ["id", "username", "role", "created_at"])


def _view_ledger():
    section("Tamper-Evident Ledger")
    entries = get_full_ledger()
    if not entries:
        info("Ledger is empty.")
        return
    for row in entries:
        print(format_ledger_row(row))


def _verify_ledger():
    section("Ledger Integrity Check")
    ok_flag, msg = verify_ledger_integrity()
    (ok if ok_flag else error)(msg)

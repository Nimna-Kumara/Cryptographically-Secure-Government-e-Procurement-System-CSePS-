"""
cli/login.py
Login screen: look up username, dispatch to appropriate role menu.
"""

from models.user import UserModel
from cli.display import header, section, ok, error, info, prompt
from cli.admin_menu import admin_menu
from cli.bidder_menu import bidder_menu
from cli.evaluator_menu import evaluator_menu


def login_screen():
    section("Login")
    username = prompt("Username")
    user = UserModel.get_by_username(username)
    if not user:
        error(f"User '{username}' not found. Please register first.")
        return

    ok(f"Welcome back, {username}! Role: {user['role']}")

    if user["role"] == "admin":
        admin_menu(username)
    elif user["role"] == "bidder":
        bidder_menu(username)
    elif user["role"] == "evaluator":
        evaluator_menu(username)
    else:
        error(f"Unknown role '{user['role']}'.")

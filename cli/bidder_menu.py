"""
cli/bidder_menu.py
Bidder CLI: submit bids, view own bids, verify bids.
"""

from services.bid_service import submit_bid, verify_bid
from services.procurement_service import list_procurements
from models.bid import BidModel
from models.user import UserModel
from cli.display import header, section, ok, error, info, prompt, menu, table
from utils.timestamp import format_display, is_deadline_passed


def bidder_menu(username: str):
    while True:
        header(f"BIDDER PORTAL — {username}")
        choice = menu([
            "View Open Procurements",
            "Submit a Bid",
            "View My Bids",
            "Verify a Bid",
        ])
        if choice == "1":
            _list_open(username)
        elif choice == "2":
            _submit_bid(username)
        elif choice == "3":
            _my_bids(username)
        elif choice == "4":
            _verify_bid()
        elif choice == "0":
            break


def _list_open(username: str):
    section("Open Procurements")
    procs = list_procurements()
    open_procs = [p for p in procs if p["status"] == "open" and not is_deadline_passed(p["deadline"])]
    if not open_procs:
        info("No open procurements at this time.")
        return
    for p in open_procs:
        print(f"  #{p['id']:>3}  {p['title']:<35}  deadline={format_display(p['deadline'])}")
        if p["description"]:
            print(f"       {p['description']}")


def _submit_bid(username: str):
    section("Submit Bid")
    proc_id_str = prompt("Procurement ID")
    try:
        proc_id = int(proc_id_str)
        amount  = float(prompt("Bid Amount (LKR)"))
        details = prompt("Bid Details / Proposal Summary")
        result  = submit_bid(username, proc_id, amount, details)
        ok(f"Bid #{result['bid_id']} submitted at {format_display(result['timestamp'])}.")
        info(f"Bid Hash: {result['bid_hash']}")
        info("Keep your bid hash for independent verification!")
    except Exception as e:
        error(str(e))


def _my_bids(username: str):
    section("My Submitted Bids")
    user = UserModel.get_by_username(username)
    if not user:
        error("User not found.")
        return
    procs = list_procurements()
    found = False
    for p in procs:
        bid = BidModel.get_by_bidder_and_procurement(user["id"], p["id"])
        if bid:
            found = True
            status = "revealed" if bid["decrypted_amount"] is not None else "encrypted"
            print(f"  Bid #{bid['id']}  Proc: '{p['title']}'  status={status}  "
                  f"submitted={format_display(bid['submitted_at'])}")
            print(f"    Hash: {bid['bid_hash']}")
            if bid["decrypted_amount"] is not None:
                print(f"    Amount: LKR {bid['decrypted_amount']:,.2f}")
    if not found:
        info("You have not submitted any bids yet.")


def _verify_bid():
    section("Verify Bid")
    bid_id_str = prompt("Bid ID to verify")
    try:
        report = verify_bid(int(bid_id_str))
        print(f"\n  Bid ID       : {report['bid_id']}")
        print(f"  Bidder       : {report['bidder']}")
        print(f"  Signature    : {'✅ Valid' if report['signature_valid'] else '❌ Invalid'}")
        print(f"  Hash         : {'✅ Intact' if report['hash_valid'] else '❌ Tampered'}")
        print(f"  In Ledger    : {'✅ Yes' if report['in_ledger'] else '❌ Missing'}")
        print(f"\n  Result       : {report['overall']}")
    except Exception as e:
        error(str(e))

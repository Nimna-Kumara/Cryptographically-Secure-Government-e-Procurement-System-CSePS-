"""
cli/evaluator_menu.py
Evaluator CLI: view procurements, reveal bids after deadline, verify bids.
"""

from services.bid_service import reveal_bids, verify_bid
from services.procurement_service import list_procurements, get_procurement
from models.bid import BidModel
from cli.display import header, section, ok, error, info, warn, prompt, menu
from utils.timestamp import format_display, is_deadline_passed


def evaluator_menu(username: str):
    while True:
        header(f"EVALUATOR PANEL — {username}")
        choice = menu([
            "View All Procurements",
            "Reveal Bids (after deadline)",
            "View Revealed Bids",
            "Verify a Bid",
        ])
        if choice == "1":
            _list_all()
        elif choice == "2":
            _reveal(username)
        elif choice == "3":
            _view_revealed()
        elif choice == "4":
            _verify_bid()
        elif choice == "0":
            break


def _list_all():
    section("All Procurements")
    procs = list_procurements()
    if not procs:
        info("No procurements found.")
        return
    for p in procs:
        deadline_passed = is_deadline_passed(p["deadline"])
        flag = "⏰ DEADLINE PASSED" if deadline_passed else "🔓 open"
        print(f"  #{p['id']:>3}  {p['title']:<35}  {p['status']:<10}  "
              f"deadline={format_display(p['deadline'])}  {flag}")


def _reveal(evaluator_username: str):
    section("Reveal Bids")
    proc_id_str = prompt("Procurement ID")
    try:
        proc_id = int(proc_id_str)
        proc    = get_procurement(proc_id)
        if not is_deadline_passed(proc["deadline"]):
            warn(f"Deadline {format_display(proc['deadline'])} has NOT passed yet.")
            warn("Bids can only be revealed after the deadline to ensure fairness.")
            return
        results = reveal_bids(proc_id, evaluator_username)
        ok(f"Revealed {len(results)} bid(s) for procurement #{proc_id}:")
        for r in results:
            if r["status"] == "decrypted":
                print(f"\n  Bid #{r['bid_id']}  Bidder: {r['bidder']}")
                print(f"    Amount  : LKR {r['amount']:,.2f}")
                print(f"    Details : {r['details']}")
            else:
                error(f"Bid #{r['bid_id']}: {r['status']}")
    except Exception as e:
        error(str(e))


def _view_revealed():
    section("Revealed Bids")
    procs = list_procurements()
    found = False
    for p in procs:
        bids = BidModel.list_for_procurement(p["id"])
        revealed = [b for b in bids if b["decrypted_amount"] is not None]
        if revealed:
            found = True
            print(f"\n  Procurement #{p['id']}: {p['title']}")
            for b in revealed:
                print(f"    Bid #{b['id']}  amount=LKR {b['decrypted_amount']:,.2f}  "
                      f"submitted={format_display(b['submitted_at'])}")
    if not found:
        info("No bids have been revealed yet.")


def _verify_bid():
    section("Verify Bid Integrity")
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

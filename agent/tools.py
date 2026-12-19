import csv
import logging
import os
from datetime import date, datetime

from langchain_core.tools import tool
from data import users_data
from objects import PurchaseItem

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# Always the same file, regardless of the working directory
TICKETS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tickets.csv")

# One row per refunded purchase. "Item" is at the end so refunds can be tracked per purchase.
HEADER = [
    "Username",
    "Refund Amount",
    "Total Amount Spent",
    "Refund Date",
    "Purchase Date",
    "Item",
]


# ---------- helpers ----------

def _normalize_date(value) -> str:
    """'2026-10-5' / '2026-10-05' / date object -> '2026-10-05'. Raises ValueError if invalid."""
    return datetime.strptime(str(value).strip(), "%Y-%m-%d").date().isoformat()


def _three_years_ago(today: date) -> date:
    try:
        return today.replace(year=today.year - 3)
    except ValueError:  # Feb 29
        return today.replace(year=today.year - 3, day=28)


def _get_purchases(user: str):
    """
    Flattens users_data[user] into a list of {"name", "price", "date"}.
    Supports both shapes per item, so the same item can be bought on several dates:
        "pen": {"price": 7, "date": "2026-10-3"}
        "pen": [{"price": 7, "date": "2026-10-3"}, {"price": 7, "date": "2027-03-01"}]
    Returns None if the user doesn't exist.
    """
    user_data = users_data.get(user)
    if user_data is None:
        return None

    purchases = []
    for name, entry in user_data.items():
        entries = entry if isinstance(entry, list) else [entry]
        for e in entries:
            purchases.append({
                "name": name,
                "price": e["price"],
                "date": _normalize_date(e["date"]),
            })
    return purchases


def _read_ledger() -> list[dict]:
    if not os.path.isfile(TICKETS_FILE) or os.path.getsize(TICKETS_FILE) == 0:
        return []
    with open(TICKETS_FILE, mode="r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _refunded_keys(user: str) -> set[tuple[str, str]]:
    """(item, purchase_date) pairs already refunded for this user."""
    return {
        (row.get("Item", "").lower(), row.get("Purchase Date", ""))
        for row in _read_ledger()
        if row.get("Username", "").lower() == user.lower()
    }


def _candidates(purchases, item: PurchaseItem):
    wanted_date = None
    if item.purchase_date:
        try:
            wanted_date = _normalize_date(item.purchase_date)
        except ValueError:
            return []  # malformed date from the LLM -> no match, handled as "not purchased"
    return [
        p for p in purchases
        if p["name"].lower() == item.name.lower()
        and (wanted_date is None or p["date"] == wanted_date)
    ]


def _resolve_items(user: str, items: list[PurchaseItem]):
    """
    Maps each requested item to ONE specific purchase and validates it.
    Returns (eligible, rejected). Eligible entries are purchase dicts;
    rejected entries are {"item": ..., "reason": ...}.
    """
    purchases = _get_purchases(user)
    refunded = _refunded_keys(user)
    today = date.today()
    cutoff = _three_years_ago(today)

    eligible, rejected = [], []
    chosen: set[tuple[str, str]] = set()  # stops the same purchase being listed twice in one request

    for item in items:
        candidates = _candidates(purchases, item)
        if not candidates:
            rejected.append({
                "item": item.name,
                "reason": "the customer did not purchase this item (or not on that date)",
            })
            continue

        open_ones = [
            p for p in candidates
            if (p["name"].lower(), p["date"]) not in refunded | chosen
        ]
        if not open_ones:
            rejected.append({"item": item.name, "reason": "this purchase was already refunded"})
            continue

        if len(open_ones) > 1 and not item.purchase_date:
            dates = ", ".join(p["date"] for p in open_ones)
            rejected.append({
                "item": item.name,
                "reason": f"the item was bought on several dates ({dates}); ask the customer which purchase date",
            })
            continue

        p = open_ones[0]
        purchase_date = date.fromisoformat(p["date"])
        if purchase_date > today:
            rejected.append({"item": item.name, "reason": "the purchase date is in the future"})
        elif purchase_date < cutoff:
            rejected.append({"item": item.name, "reason": "the purchase is older than 3 years"})
        else:
            eligible.append(p)
            chosen.add((p["name"].lower(), p["date"]))

    return eligible, rejected


# ---------- tools ----------

@tool
def check_current_date(user: str) -> str:
    """
    Returns today's date.

    Args:
        user (str): Username
    Returns:
        str: Today's date in YYYY-MM-DD format
    """
    logging.info("using the date tool")
    return date.today().isoformat()


@tool
def get_user_purchase_history(user: str) -> dict:
    """
    Takes the user's username and returns their full purchase history,
    including which purchases were already refunded.

    Args:
        user (str): The user's username
    Returns:
        dict: The user's purchases (name, price, date, already_refunded)
    """
    logging.info(f"using get_user_purchase_history on user: {user}")
    purchases = _get_purchases(user)
    if purchases is None:
        return {"status": "There was no username found"}
    refunded = _refunded_keys(user)
    return {
        "purchases": [
            {**p, "already_refunded": (p["name"].lower(), p["date"]) in refunded}
            for p in purchases
        ]
    }


@tool
def refund_duplication_check(user: str, items: list[PurchaseItem]) -> dict:
    """
    Checks which of the requested items were already refunded for this user.

    Args:
        user (str): Username
        items (list[PurchaseItem]): The items the customer wants to return
    Returns:
        dict: {"already_refunded": [...item names...], "not_yet_refunded": [...item names...]}
    """
    logging.info(f"using refund_duplication_check for user: {user}, items: {items}")
    purchases = _get_purchases(user)
    if purchases is None:
        return {"status": "There was no username found"}

    refunded = _refunded_keys(user)
    already, not_yet = [], []
    for item in items:
        candidates = _candidates(purchases, item)
        if candidates and all((p["name"].lower(), p["date"]) in refunded for p in candidates):
            already.append(item.name)
        else:
            not_yet.append(item.name)
    return {"already_refunded": already, "not_yet_refunded": not_yet}


@tool
def calculate_the_correct_refund(user: str, items: list[PurchaseItem]) -> dict:
    """
    Validates the requested items (purchased, not already refunded, within 3 years,
    not in the future) and returns the refund value for the eligible ones only.

    Args:
        user (str): Username
        items (list[PurchaseItem]): The items to be refunded
    Returns:
        dict: {"eligible": [...], "rejected": [{"item", "reason"}], "refund_total": int}
    """
    logging.info(f"using calculate_the_correct_refund on user: {user}, items: {items}")
    if _get_purchases(user) is None:
        return {"status": "There was no username found"}

    eligible, rejected = _resolve_items(user, items)
    return {
        "eligible": eligible,
        "rejected": rejected,
        "refund_total": sum(p["price"] for p in eligible),
    }


@tool
def issue_refund_ticket(user: str, items: list[PurchaseItem]) -> str:
    """
    Issues the refund ticket and logs ONE ROW PER REFUNDED PURCHASE in tickets.csv:
    Username, Refund Amount, Total Amount Spent, Refund Date, Purchase Date, Item.
    The amount is recomputed from the purchase data; nothing is written if any item is not eligible.

    Args:
        user (str): Username
        items (list[PurchaseItem]): The items to refund (only eligible ones)
    Returns:
        str: Ticket confirmation, or the reasons it was refused
    """
    logging.info(f"using issue_refund_ticket for user: {user}, items: {items}")
    purchases = _get_purchases(user)
    if purchases is None:
        return "There was no username found"

    eligible, rejected = _resolve_items(user, items)
    if rejected or not eligible:
        return f"NO ticket was issued. Problems: {rejected or 'no items given'}"

    total_spent = sum(p["price"] for p in purchases)  # everything the user ever bought
    refund_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    needs_header = not os.path.isfile(TICKETS_FILE) or os.path.getsize(TICKETS_FILE) == 0

    with open(TICKETS_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if needs_header:
            writer.writerow(HEADER)
        for p in eligible:
            writer.writerow([user, p["price"], total_spent, refund_date, p["date"], p["name"]])

    total_refund = sum(p["price"] for p in eligible)
    logging.info(f"Ticket written to {TICKETS_FILE}")
    return f"A refund ticket has been issued successfully with the amount of {total_refund}."
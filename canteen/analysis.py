"""Part A: clean the canteen's orders and answer the manager's questions.

Write each function so it does exactly what its docstring says. `load_menu` is done for you.
You may use the standard library, or pandas if you prefer (add it to requirements.txt).
"""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")
_DATE_FORMATS = ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M")
_WHOLE_NUMBER_RE = re.compile(r"^\d+$")


def load_menu(path: str | Path) -> dict[str, dict]:
    """The menu as {item: {"category": str, "price": float}}. Done for you."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path: str | Path) -> list[dict]:
    """Every row of the raw orders CSV as a dict of strings (keys = the CSV's header), in file order."""
    with open(path, newline="", encoding="utf-8") as f:
        return [
            {k: (v if v is not None else "") for k, v in row.items() if k is not None}
            for row in csv.DictReader(f)
        ]


def _parse_timestamp(raw: object) -> datetime | None:
    """Parse a timestamp in YYYY-MM-DD HH:MM or DD/MM/YYYY HH:MM format."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _parse_positive_int(raw: object) -> int | None:
    """Parse a positive whole number; return None for 0, negatives, decimals, or invalid text."""
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw > 0 else None
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not _WHOLE_NUMBER_RE.fullmatch(text):
        return None
    value = int(text)
    return value if value > 0 else None


def _normalize_item(raw: object, menu_lookup: dict[str, str]) -> str | None:
    """Tidy an item name and match it against the menu; return None if not on the menu."""
    if not isinstance(raw, str):
        return None
    collapsed = " ".join(raw.split())
    if not collapsed:
        return None
    return menu_lookup.get(collapsed.lower())


def _clean_row(row: dict, menu: dict[str, dict], menu_lookup: dict[str, str]) -> dict | None:
    """Validate and normalize one raw order row; return None if any field is broken."""
    order_id = str(row.get("order_id") or "").strip()
    student_id = str(row.get("student_id") or "").strip()
    if not order_id or not student_id:
        return None

    ts = _parse_timestamp(row.get("timestamp"))
    qty = _parse_positive_int(row.get("qty"))
    item = _normalize_item(row.get("item"), menu_lookup)
    payment = str(row.get("payment") or "").strip().lower()

    if ts is None or qty is None or item is None or payment not in PAYMENTS:
        return None

    return {
        "order_id": order_id,
        "ts": ts,
        "student_id": student_id,
        "item": item,
        "qty": qty,
        "payment": payment,
        "price": float(menu[item]["price"]),
    }


def clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]:
    """The orders you can trust, in file order. For each raw row:

    - an order_id seen before is a duplicate: keep only the first;
    - the timestamp is "YYYY-MM-DD HH:MM" or "DD/MM/YYYY HH:MM"; anything else: drop the row;
    - qty must be a whole number above 0, else drop the row;
    - the item name may have extra spaces or odd capitals ("  SAMOSA", "vada  pav"): tidy it to the menu's name
      (single spaces, Title Case); an item not on the menu: drop the row;
    - payment is cash, upi or card in any case, with spaces around it: store it lower case; anything else: drop;
    - ignore the raw price column: the price is the menu's.

    Each clean order is a dict with exactly these keys:
    {"order_id": str, "ts": datetime, "student_id": str, "item": str, "qty": int, "payment": str, "price": float}
    """
    menu_lookup = {" ".join(name.split()).lower(): name for name in menu}
    cleaned: list[dict] = []
    seen_ids: set[str] = set()

    for row in rows:
        order = _clean_row(row, menu, menu_lookup)
        if order is None or order["order_id"] in seen_ids:
            continue
        seen_ids.add(order["order_id"])
        cleaned.append(order)

    return cleaned


def total_revenue(orders: list[dict]) -> float:
    """The money taken: the sum of qty * price, rounded to 2 decimals."""
    return round(sum(order["qty"] * order["price"] for order in orders), 2)


def top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]:
    """The n items sold most, as (item, total quantity), most first; a tie goes in alphabetical order."""
    if n <= 0 or not orders:
        return []
    totals: Counter[str] = Counter()
    for order in orders:
        totals[order["item"]] += order["qty"]
    return sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))[:n]


def busiest_hour(orders: list[dict]) -> int:
    """The hour of the day (0-23) with the most orders (count orders, not quantity); a tie gives the earlier hour."""
    if not orders:
        return 0
    hour_counts = Counter(order["ts"].hour for order in orders)
    return min(hour_counts, key=lambda hour: (-hour_counts[hour], hour))


def revenue_by_day(orders: list[dict]) -> dict[str, float]:
    """Money taken per day as {"YYYY-MM-DD": revenue rounded to 2 decimals}, in date order."""
    totals: defaultdict[str, float] = defaultdict(float)
    for order in orders:
        day = order["ts"].strftime("%Y-%m-%d")
        totals[day] += order["qty"] * order["price"]
    return {day: round(totals[day], 2) for day in sorted(totals)}

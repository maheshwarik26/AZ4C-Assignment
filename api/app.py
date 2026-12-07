"""Part C (stretch): a small API over your cleaned data.

    uvicorn api.app:app --reload      then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from canteen.analysis import busiest_hour, clean, load_menu, load_orders, top_items, total_revenue

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Canteen")


def orders() -> list[dict]:
    """Load and clean canteen orders from disk."""
    menu = load_menu(ROOT / "data" / "menu.csv")
    return clean(load_orders(ROOT / "data" / "orders.csv"), menu)


@app.get("/summary")
def summary() -> dict:
    """{"total_revenue": float, "busiest_hour": int, "top_items": [{"item": str, "qty": int}, ...] (the top 3)}"""
    cleaned = orders()
    return {
        "total_revenue": total_revenue(cleaned),
        "busiest_hour": busiest_hour(cleaned),
        "top_items": [{"item": item_name, "qty": qty} for item_name, qty in top_items(cleaned, 3)],
    }


@app.get("/items/{name}")
def item(name: str) -> dict:
    """{"item": str, "qty": int, "revenue": float} for one menu item (any capitals); 404 when it isn't on the menu."""
    menu = load_menu(ROOT / "data" / "menu.csv")
    lookup = {" ".join(menu_item.split()).lower(): menu_item for menu_item in menu}
    canonical = lookup.get(" ".join(name.split()).lower())
    if canonical is None:
        raise HTTPException(status_code=404, detail=f"Item not on menu: {name}")

    cleaned = orders()
    matching = [order for order in cleaned if order["item"] == canonical]
    qty = sum(order["qty"] for order in matching)
    revenue = round(sum(order["qty"] * order["price"] for order in matching), 2)
    return {"item": canonical, "qty": qty, "revenue": revenue}

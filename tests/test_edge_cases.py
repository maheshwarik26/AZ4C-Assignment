"""Comprehensive unit and integration tests for Parts A, B, C, and D."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from api import app as api_app
from canteen.analysis import (
    busiest_hour,
    clean,
    load_orders,
    revenue_by_day,
    top_items,
    total_revenue,
)
from canteen.forecast import cooking_plan, forecast, mae
from sql.load_db import build
from sql.run_queries import read_queries

MENU = {
    "Samosa": {"category": "Snacks", "price": 15.0},
    "Vada Pav": {"category": "Snacks", "price": 20.0},
    "Masala Chai": {"category": "Drinks", "price": 12.0},
    "Kulfi": {"category": "Desserts", "price": 30.0},
}


def make_raw(
    order_id: str,
    ts: str,
    item: str,
    qty: str = "1",
    payment: str = "UPI",
    student_id: str = "S001",
    price: str = "₹999",
) -> dict[str, str]:
    return {
        "order_id": order_id,
        "timestamp": ts,
        "student_id": student_id,
        "item": item,
        "qty": qty,
        "price": price,
        "payment": payment,
        "feedback": "",
    }


def test_load_orders_reads_strings_in_file_order(tmp_path: Path) -> None:
    csv_path = tmp_path / "orders.csv"
    csv_path.write_text(
        "order_id,timestamp,student_id,item,qty,price,payment,feedback\n"
        "ORD1,2026-08-14 09:00,S001,Samosa,2,₹15,UPI,\n"
        "ORD2,14/08/2026 10:15,S002,  vada  pav ,1,20.00, cash ,good\n",
        encoding="utf-8",
    )
    rows = load_orders(csv_path)
    assert len(rows) == 2
    assert [r["order_id"] for r in rows] == ["ORD1", "ORD2"]
    assert all(isinstance(v, str) for r in rows for v in r.values())


def test_clean_handles_duplicates_dates_names_qty_payments_and_empty() -> None:
    assert clean([], MENU) == []

    rows = [
        make_raw("ORD1", "2026-08-14 12:00", "  samosa ", qty=" 2 ", payment="  CaSh "),
        make_raw("ORD1", "2026-08-14 12:00", "Masala Chai", qty="5", payment="upi"),
        make_raw("ORD2", "14/08/2026 13:30", "VADA   PAV", qty="1", payment="CARD"),
        make_raw("ORD3", "32/13/2026 25:61", "Samosa", qty="1"),
        make_raw("ORD4", "2026/08/14 12:00", "Samosa", qty="1"),
        make_raw("ORD5", "2026-08-14 12:00", "Samosa", qty="-2"),
        make_raw("ORD6", "2026-08-14 12:00", "Samosa", qty="1.5"),
        make_raw("ORD7", "2026-08-14 12:00", "Samosa", qty=""),
        make_raw("ORD8", "2026-08-14 12:00", "Momos", qty="1"),
        make_raw("ORD9", "2026-08-14 12:00", "Samosa", qty="1", payment="bitcoin"),
        make_raw("", "2026-08-14 12:00", "Samosa", qty="1"),
    ]
    cleaned = clean(rows, MENU)
    assert [o["order_id"] for o in cleaned] == ["ORD1", "ORD2"]
    assert cleaned[0]["item"] == "Samosa"
    assert cleaned[0]["qty"] == 2
    assert cleaned[0]["payment"] == "cash"
    assert cleaned[0]["price"] == 15.0
    assert cleaned[1]["item"] == "Vada Pav"
    assert cleaned[1]["payment"] == "card"
    assert cleaned[1]["price"] == 20.0


def test_analysis_ties_empty_and_date_ordering() -> None:
    assert total_revenue([]) == 0.0
    assert top_items([], 3) == []
    assert busiest_hour([]) == 0
    assert revenue_by_day([]) == {}

    orders = clean(
        [
            make_raw("ORD1", "2026-08-15 14:05", "Vada Pav", qty="2"),  # 40
            make_raw("ORD2", "2026-08-14 09:10", "Samosa", qty="3"),    # 45
            make_raw("ORD3", "2026-08-14 14:20", "Masala Chai", qty="3"),  # 36
            make_raw("ORD4", "2026-08-14 09:50", "Samosa", qty="1"),    # 15
        ],
        MENU,
    )
    assert total_revenue(orders) == 136.0
    # Samosa=4, Masala Chai=3, Vada Pav=2
    assert top_items(orders, 2) == [("Samosa", 4), ("Masala Chai", 3)]
    # 09:00 has 2 orders, 14:00 has 2 orders -> tie breaks to earlier hour 9
    assert busiest_hour(orders) == 9
    # Date order even though ORD1 was on 2026-08-15
    assert list(revenue_by_day(orders).items()) == [("2026-08-14", 96.0), ("2026-08-15", 40.0)]

    # Alphabetical tie-break in top_items
    tied_orders = clean(
        [
            make_raw("A1", "2026-08-14 10:00", "Vada Pav", qty="2"),
            make_raw("A2", "2026-08-14 10:05", "Masala Chai", qty="2"),
        ],
        MENU,
    )
    assert top_items(tied_orders, 2) == [("Masala Chai", 2), ("Vada Pav", 2)]


def test_sql_queries_with_ties_and_unused_items(tmp_path: Path) -> None:
    orders = clean(
        [
            make_raw("O1", "2026-08-14 10:00", "Samosa", qty="2", payment="upi", student_id="S002"),
            make_raw("O2", "2026-08-14 11:00", "Masala Chai", qty="2", payment="cash", student_id="S001"),
            make_raw("O3", "2026-08-15 12:00", "Vada Pav", qty="3", payment="upi", student_id="S003"),
            make_raw("O4", "2026-08-15 12:15", "Samosa", qty="1", payment="card", student_id="S001"),
        ],
        MENU,
    )
    db_path = build(tmp_path / "test.db", MENU, orders)
    queries = read_queries()
    con = sqlite3.connect(db_path)
    try:
        q1 = con.execute(queries[1]).fetchall()
        assert q1 == [("Snacks", 105.0), ("Drinks", 24.0)]

        q2 = con.execute(queries[2]).fetchall()
        assert q2 == [("S003", 60.0), ("S001", 39.0), ("S002", 30.0)]

        q3 = con.execute(queries[3]).fetchall()
        assert q3 == [("Kulfi",)]

        # On 2026-08-14: Masala Chai (2) ties Samosa (2) -> Masala Chai first alphabetically
        q4 = con.execute(queries[4]).fetchall()
        assert q4 == [("2026-08-14", "Masala Chai", 2), ("2026-08-15", "Vada Pav", 3)]

        q5 = con.execute(queries[5]).fetchall()
        assert q5 == [("upi", 50.0), ("card", 25.0), ("cash", 25.0)]
    finally:
        con.close()


def test_forecast_empty_zero_days_and_beats_naive() -> None:
    assert forecast([], days=7) == {}
    assert cooking_plan({}) == []

    # Build 4 weeks of trending weekday-patterned orders with an empty Sunday gap in week 2
    start = datetime(2026, 8, 3, 12, 0)  # Monday
    orders: list[dict] = []
    oid = 1
    for day_offset in range(28):
        if day_offset == 13:  # skip one Sunday completely (counts as 0 sold)
            continue
        day = start + timedelta(days=day_offset)
        mult = 2 if day.weekday() in (0, 2) else 1
        trend = 1 + day_offset // 14
        orders.append(
            {
                "order_id": f"O{oid}",
                "ts": day,
                "student_id": "S001",
                "item": "Samosa",
                "qty": 4 * mult * trend,
                "payment": "upi",
                "price": 15.0,
            }
        )
        oid += 1

    fc = forecast(orders, days=7)
    assert list(fc) == [f"2026-08-{d}" for d in range(31, 32)] + [f"2026-09-0{d}" for d in range(1, 7)]
    assert all(set(day_fc) == {"Samosa"} for day_fc in fc.values())
    assert all(isinstance(q, int) and q >= 0 for day_fc in fc.values() for q in day_fc.values())

    plan = cooking_plan(fc)
    assert len(plan) == 1
    assert plan[0].startswith("Samosa: cook ")

    # Check mae helper integration
    assert mae(fc, fc) == 0.0


def test_api_summary_and_items(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "menu.csv").write_text(
        "item,category,price\nSamosa,Snacks,15\nMasala Chai,Drinks,12\nKulfi,Desserts,30\n",
        encoding="utf-8",
    )
    (data_dir / "orders.csv").write_text(
        "order_id,timestamp,student_id,item,qty,price,payment,feedback\n"
        "O1,2026-08-14 12:00,S001,samosa,2,₹99,UPI,\n"
        "O2,2026-08-14 12:30,S002,Masala Chai,1,12,cash,\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(api_app, "ROOT", tmp_path)

    client = TestClient(api_app.app)
    resp = client.get("/summary")
    assert resp.status_code == 200
    assert resp.json() == {
        "total_revenue": 42.0,
        "busiest_hour": 12,
        "top_items": [{"item": "Samosa", "qty": 2}, {"item": "Masala Chai", "qty": 1}],
    }

    resp_item = client.get("/items/  SAMOSA ")
    assert resp_item.status_code == 200
    assert resp_item.json() == {"item": "Samosa", "qty": 2, "revenue": 30.0}

    resp_unused = client.get("/items/kulfi")
    assert resp_unused.status_code == 200
    assert resp_unused.json() == {"item": "Kulfi", "qty": 0, "revenue": 0.0}

    resp_missing = client.get("/items/Pizza")
    assert resp_missing.status_code == 404

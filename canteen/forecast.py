"""Part D: forecast how much of each item the canteen will sell, and turn it into a cooking plan.

Write `forecast` and `cooking_plan` so they do exactly what their docstrings say. `mae` is done for you: use it in
RESEARCH.md to compare your methods on a held-back last week of your own data.
You may use the standard library, numpy or pandas (add what you use to requirements.txt).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta


def _aggregate_daily_counts(
    orders: list[dict],
) -> tuple[list[date], list[str], dict[tuple[date, str], int]]:
    """Build a dense daily calendar from first to last order date and sum quantities per (date, item)."""
    items = sorted({order["item"] for order in orders})
    order_dates = [order["ts"].date() for order in orders]
    first_day, last_day = min(order_dates), max(order_dates)
    num_days = (last_day - first_day).days + 1
    calendar = [first_day + timedelta(days=offset) for offset in range(num_days)]

    counts: defaultdict[tuple[date, str], int] = defaultdict(int)
    for order in orders:
        counts[(order["ts"].date(), order["item"])] += order["qty"]
    return calendar, items, counts


def _fit_linear_trend(values: list[float]) -> tuple[float, float]:
    """Fit ordinary least squares y = intercept + slope * t for t = 0..n-1."""
    n = len(values)
    if n < 14:
        mean_val = sum(values) / n if n else 0.0
        return 0.0, mean_val

    t_mean = (n - 1) / 2.0
    y_mean = sum(values) / n
    denom = sum((t - t_mean) ** 2 for t in range(n))
    if denom == 0.0:
        return 0.0, y_mean
    slope = sum((t - t_mean) * (y - y_mean) for t, y in enumerate(values)) / denom
    intercept = y_mean - slope * t_mean
    return slope, intercept


def _weekday_indices(calendar: list[date], daily_totals: list[int]) -> dict[int, float]:
    """Compute multiplicative weekday demand factors relative to the overall daily average."""
    mean_all = sum(daily_totals) / len(daily_totals) if daily_totals else 0.0
    if mean_all <= 0.0:
        return {wd: 1.0 for wd in range(7)}

    by_weekday: defaultdict[int, list[int]] = defaultdict(list)
    for day, total in zip(calendar, daily_totals):
        by_weekday[day.weekday()].append(total)

    return {
        wd: (sum(by_weekday[wd]) / len(by_weekday[wd])) / mean_all if by_weekday[wd] else 1.0
        for wd in range(7)
    }


def forecast(orders: list[dict], days: int = 7) -> dict[str, dict[str, int]]:
    """Predict how many of each item will be sold on each of the `days` days after the last order date.

    `orders` are clean orders (what Part A's clean() returns). Return
    {"YYYY-MM-DD": {item: quantity, ...}, ...} with:

    - exactly `days` dates: the day after the last order date, the day after that, and so on, in date order;
    - every item that appears in `orders`, on every date;
    - each quantity a whole number (int), 0 or more.

    A day between the first and last order date with no orders counts as 0 sold.
    """
    if not orders or days <= 0:
        return {}

    calendar, items, counts = _aggregate_daily_counts(orders)
    daily_totals = [sum(counts[(day, item)] for item in items) for day in calendar]
    grand_total = sum(daily_totals)

    item_shares = {
        item: (sum(counts[(day, item)] for day in calendar) / grand_total) if grand_total > 0 else 0.0
        for item in items
    }
    wd_factors = _weekday_indices(calendar, daily_totals)
    deseasonalized = [
        total / max(wd_factors[day.weekday()], 1e-6)
        for day, total in zip(calendar, daily_totals)
    ]
    slope, intercept = _fit_linear_trend(deseasonalized)

    n = len(calendar)
    last_day = calendar[-1]
    result: dict[str, dict[str, int]] = {}
    for step in range(1, days + 1):
        target_date = last_day + timedelta(days=step)
        t = n - 1 + step
        base_level = max(0.0, intercept + slope * t)
        predicted_total = base_level * wd_factors[target_date.weekday()]
        result[target_date.strftime("%Y-%m-%d")] = {
            item: max(0, int(round(predicted_total * item_shares[item])))
            for item in items
        }
    return result


def cooking_plan(fc: dict[str, dict[str, int]]) -> list[str]:
    """One line per item for the cook, items in alphabetical order.

    `fc` is what forecast() returns. Each line starts with "<item>: cook <total> over the next <n> days", where
    <total> is the sum of that item's forecast and <n> is the number of dates in `fc`. After that, add anything that
    helps the cook, for example the busiest day:
    "Samosa: cook 84 over the next 7 days, most on Wed 2026-09-16 (16)"
    """
    if not fc:
        return []

    dates = sorted(fc)
    items = sorted({item for day_counts in fc.values() for item in day_counts})
    num_days = len(dates)
    lines: list[str] = []

    for item in items:
        total = sum(fc[d].get(item, 0) for d in dates)
        peak_date = max(dates, key=lambda d: fc[d].get(item, 0))
        peak_qty = fc[peak_date].get(item, 0)
        peak_weekday = datetime.strptime(peak_date, "%Y-%m-%d").strftime("%a")
        lines.append(
            f"{item}: cook {total} over the next {num_days} days, most on {peak_weekday} {peak_date} ({peak_qty})"
        )
    return lines


def mae(fc: dict[str, dict[str, int]], actual: dict[str, dict[str, int]]) -> float:
    """Mean absolute error: the average of |forecast - actual| over every (date, item) in `actual`. Done for you.

    A date or item missing from `fc` counts as a forecast of 0. Lower is better.
    """
    errors = [abs(fc.get(d, {}).get(i, 0) - q) for d in actual for i, q in actual[d].items()]
    return sum(errors) / len(errors)

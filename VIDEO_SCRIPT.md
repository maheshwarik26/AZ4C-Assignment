# Video Presentation Outline (<= 5 Minutes)

> Target length: ~4 minutes 15 seconds (leaves buffer under the 5-minute limit).
> Setup before recording: Terminal open at repo root (`l1/`), `.venv` activated, `data/orders.csv` & `data/menu.csv` already generated, `RESEARCH.md` and `canteen/forecast.py` open in your editor.

---

## 0:00 – 0:30 | Intro & Problem Framing
- **On screen**: Show `README.md` / repo folder structure (`canteen/`, `sql/`, `api/`, `tests/`, `RESEARCH.md`).
- **Say**:
  - "Hi, I'm Maheshwari. For the AZ4C Campus Challenge, I chose **Level 1: Canteen Food Waste**."
  - "The problem is that the canteen cooks a flat amount daily—wasting food on slow days like Sunday and running out on peak days like Wednesday. My goal is to clean the messy billing logs, answer the manager's SQL questions, and forecast the next 7 days per item."

## 0:30 – 2:15 | Live Demo: Running the Solution
- **On screen**: Run these commands one by one in the terminal:
  1. `python -m pytest -v`
     - **Say**: "All 11 tests pass—covering the 5 starter tests plus my edge-case tests for duplicate IDs, both date formats, invalid quantities, SQL ties, missing zero-sale days, and the FastAPI endpoints."
  2. `python sql/load_db.py` then `python sql/run_queries.py`
     - **Say**: "Here are the 4,124 cleaned orders loaded into SQLite (out of 4,731 raw rows), and the 5 manager queries: Meals leads revenue at ₹131,720, Kulfi and Samosa had zero orders, and UPI leads payments at 38.4%."
  3. Run the forecast & cooking plan command:
     `python -c "from canteen.analysis import load_menu, load_orders, clean; from canteen.forecast import forecast, cooking_plan; orders = clean(load_orders('data/orders.csv'), load_menu('data/menu.csv')); print('\n'.join(cooking_plan(forecast(orders, 7))))"`
     - **Say**: "Here is the 7-day cooking plan for next week (`2026-09-14` to `2026-09-20`), showing exact weekly totals and the peak day—mostly Wednesday—for each active item."

## 2:15 – 4:00 | Deep Dive: One Design Choice (Why Pooled Trend × Weekday × Share)
- **On screen**: Switch to `RESEARCH.md` (Section 1 & Section 2 table) and briefly show `forecast()` in `canteen/forecast.py`.
- **Say (in your own words)**:
  - "When I explored the 10 weeks of data, I noticed two big things: first, Wednesdays average ~141 items while Sundays average ~26; second, weekly volume grew ~16–20% from 602 items in Week 1 to ~700–780 in Weeks 9–10."
  - "I held back my last 7 days (`2026-09-07` to `2026-09-13`) and tested several methods against the naive 'next Monday = last Monday' baseline (`MAE 4.214`)."
  - "What didn't work well was fitting a separate regression per item (`MAE 3.122`, rolling `3.357`): individual items sell only 0 to 25 units a day, so 8 regression parameters per item just overfit random daily noise."
  - "Also, a plain all-weeks weekday average lags behind the upward growth trend—it predicted 655 total items for Week 10 vs 697 actual."
  - "So I chose **Pooled trend × weekday × item share**: I estimate the weekday pattern and linear growth trend on the **total daily canteen volume** (where the signal is much smoother), and then split each day's predicted total across items using their historical share. On the held-out week, this cut MAE by **30.0%** (`4.214 -> 2.949`), dropped food waste from **249 to 157 units**, and gave the best rolling 3-week MAE (`3.068`)."

## 4:00 – 4:25 | Wrap-Up & Next Steps
- **On screen**: Show `git status` cleanly showing no `data/*.csv` or `canteen.db` tracked.
- **Say**:
  - "With more time, I'd add academic calendar flags for exam weeks and holidays, and tune over/under-cooking penalties by item perishability. Thanks for watching!"

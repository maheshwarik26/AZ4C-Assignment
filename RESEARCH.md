# Research note: forecasting the canteen's demand

## 1. What I noticed in the data

After cleaning `data/orders.csv` (4,731 raw rows -> 4,124 valid orders across 70 days from `2026-07-06` to `2026-09-13`, with 14 active items and 2 menu items never ordered: `Kulfi` and `Samosa`), two clear patterns stand out:

1. **Strong weekday seasonality**: Mid-week days are over 5x busier than Sunday. Average daily items sold across the 10 weeks:
   - Mon: **129.9**, Tue: **105.4**, Wed: **141.4** (busiest), Thu: **115.5**, Fri: **84.9**, Sat: **58.7**, Sun: **25.6** (slowest).
2. **Steady upward trend across weeks**: Weekly total items sold rose from **602** in Week 1 (`2026-07-06`..`2026-07-12`) to **692** in Week 6, **782** in Week 9, and **697** in Week 10 (~+16–20% over 10 weeks).

### Data cleaning comparison (Rule-based vs. Fuzzy matching)
Before forecasting, I compared **strict rule-based normalization** (collapse whitespace, case-insensitive exact match against `menu.csv`) against **fuzzy matching** (`difflib.get_close_matches`, cutoff `0.5`) on the 41 invalid item rows (`Pizza`, `Momos`, `Burger`):
- **Rule-based**: Kept all valid spacing/casing variants (e.g., `"  SAMOSA"`, `"vada  pav"`), dropped 223 duplicate `order_id`s, 188 bad timestamps, 164 invalid quantities (`<= 0` or blank), and all 41 off-menu items.
- **Fuzzy matching (what didn't work)**: Mapped 14 `"Momos"` typo rows onto `"Samosa"` — an item that was actually **never ordered** in the dataset! Rule-based matching was clearly safer because off-menu typos must be dropped rather than misattributed.

---

## 2. The methods I compared

I hid my last 7 days (from **2026-09-07** to **2026-09-13**, total actual demand = **697** items), trained each method on the prior 9 weeks (`2026-07-06` to `2026-09-06`), and measured `mae()`, RMSE, Waste (total over-predicted units), and Shortage (total under-predicted units). I also ran a **rolling 3-week check** (holding out Weeks 8, 9, and 10) to avoid overfitting to a single test week.

| Method | How it works, in one line | MAE (Week 10) | RMSE (Week 10) | Waste / Shortage | Rolling 3-wk avg MAE |
| --- | --- | ---: | ---: | ---: | ---: |
| Simple guess: last week's same day | Next Monday = last Monday | 4.214 | 5.611 | 249 / 164 | 4.289 |
| Same-weekday average (all weeks) | Mean of all past Mondays for Monday, etc. | **2.837** | 4.086 | 118 / 160 | 3.136 |
| Moving average (14d) × weekday | Last 14-day item mean scaled by weekday factor | 3.000 | 4.071 | 160 / 134 | 3.119 |
| Per-item OLS (trend + weekday) | Separate linear trend + 6 weekday dummies per item | 3.122 | 4.182 | 177 / 129 | 3.357 |
| **Pooled trend × weekday × share** | Linear trend on deseasonalized canteen total × weekday factor × item share | 2.949 | **3.989** | 157 / 132 | **3.068** |

---

## 3. What I chose and why

I chose **Pooled trend × weekday × item share** (`forecast()` in `canteen/forecast.py`):

1. **Lower error and more reliable across weeks**: It achieves the **lowest RMSE (3.989)** on the held-out week and the **lowest rolling 3-week MAE (3.068)** across Weeks 8–10.
2. **Captures growth without overfitting**:
   - *What didn't work*: **Per-item OLS** fits 8 parameters on noisy small daily item counts (often 0–25 units/day), which overfit and performed worse (`MAE 3.122`, rolling `3.357`).
   - *Why pooled beats flat averages*: Although the **all-weeks same-weekday average** happened to score slightly lower MAE on Week 10 (`2.837` vs `2.949`) because Week 10 dipped back from Week 9's spike (`782 -> 697`), it predicted only **655** total items vs. **697** actual (high shortage of 160) because averaging Weeks 1–9 pulls the prediction down toward Week 5. Estimating the trend and weekday multipliers on the **pooled canteen total** (~50–150 items/day) reduces noise while still tracking the upward growth into future weeks.
3. **Easy to explain to the canteen manager**: *"First estimate how busy the canteen will be overall next week based on recent growth, adjust for the day of the week (Wednesday peak vs. Sunday slow), and split that total across menu items by each item's popularity."*

---

## 4. One number that shows it works

On the held-out week (`2026-09-07` to `2026-09-13`), my chosen method's MAE (**2.949**) is **30.0% lower** than the simple last-week guess (**4.214**), cutting wasted units from **249** down to **157** (-36.9%) while also reducing shortages from **164** to **132**. Across the 3-week rolling evaluation, it beats the naive baseline by **28.5%** (`3.068` vs `4.289`).

---

## 5. What I would try next

With more time or richer canteen data, I would incorporate:
1. **Academic calendar flags**: Exam weeks, campus fests, and public holidays cause sudden drops or spikes that pure trend/weekday models cannot anticipate.
2. **Asymmetric waste vs. stockout cost**: Instead of rounding to the symmetric mean, cook slightly above/below depending on item perishability and margin (e.g., shelf-stable snacks vs. cooked meals).
3. **Exponentially weighted item shares**: If student preferences shift over the semester (e.g., Cold Coffee vs. Masala Chai as seasons change), weighting recent weeks' item shares higher would adapt faster.

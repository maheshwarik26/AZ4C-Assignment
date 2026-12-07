-- Part B: write one query under each question. Tables: menu(item, category, price) and
-- orders(order_id, ts, day, hour, student_id, item, qty, payment). Money = qty * the menu's price.

-- Q1 Revenue per menu category, highest first. Columns: category, revenue (rounded to 2 decimals).
SELECT
    m.category,
    ROUND(SUM(o.qty * m.price), 2) AS revenue
FROM orders AS o
JOIN menu AS m ON m.item = o.item
GROUP BY m.category
ORDER BY revenue DESC, m.category ASC;

-- Q2 The top 5 students by money spent, highest first (a tie: by student_id). Columns: student_id, spent (2 decimals).
SELECT
    o.student_id,
    ROUND(SUM(o.qty * m.price), 2) AS spent
FROM orders AS o
JOIN menu AS m ON m.item = o.item
GROUP BY o.student_id
ORDER BY spent DESC, o.student_id ASC
LIMIT 5;

-- Q3 The menu items nobody ordered, in alphabetical order. Column: item.
SELECT m.item
FROM menu AS m
LEFT JOIN orders AS o ON o.item = m.item
WHERE o.order_id IS NULL
ORDER BY m.item ASC;

-- Q4 For each day, the item sold most by quantity (a tie: the item first alphabetically), in date order.
--    Columns: day, item, qty.
WITH daily_totals AS (
    SELECT day, item, SUM(qty) AS qty
    FROM orders
    GROUP BY day, item
),
ranked AS (
    SELECT
        day,
        item,
        qty,
        ROW_NUMBER() OVER (PARTITION BY day ORDER BY qty DESC, item ASC) AS rn
    FROM daily_totals
)
SELECT day, item, qty
FROM ranked
WHERE rn = 1
ORDER BY day ASC;

-- Q5 The share of orders paid by each payment method, as a percentage rounded to 1 decimal, highest first
--    (a tie: by payment). Columns: payment, pct.
SELECT
    payment,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 1) AS pct
FROM orders
GROUP BY payment
ORDER BY pct DESC, payment ASC;

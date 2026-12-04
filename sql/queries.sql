-- 7 business queries. Each starts with a "-- name: <id>" line (parsed by src/03_load_sql.py).
-- Business questions:
--  Q1 What is the overall default rate and money at risk?
--  Q2 Default rate by grade (and its risk band)?
--  Q3 Default rate by income band?
--  Q4 Which loan purposes are riskiest?
--  Q5 How does default rate change with DTI band (CASE expression)?
--  Q6 Is the monthly default rate rising or falling (window function LAG)?
--  Q7 Drill-down: grade x income band hot-spots
--
-- ORACLE DIFFERENCES
--  * ROUND(x,2), SUM, COUNT, LAG, CASE, JOIN work the same.
--  * SQLite integer division truncates, so we multiply by 100.0; in Oracle plain 100*a/b is fine.
--  * SQLite uses LIMIT n; Oracle uses FETCH FIRST n ROWS ONLY.
--  * "year" / "month" are reserved-looking words in Oracle; rename columns (e.g. cal_year) if needed.

-- name: q1_overall_kpis
SELECT COUNT(*)                                        AS total_loans,
       SUM(f.default_flag)                             AS defaulted_loans,
       ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct,
       ROUND(SUM(f.loan_amount), 0)                    AS total_funded,
       ROUND(SUM(CASE WHEN f.default_flag = 1 THEN f.loan_amount ELSE 0 END), 0) AS amount_at_default
FROM fact_loans f;

-- name: q2_default_by_grade
SELECT g.grade, g.risk_band,
       COUNT(*)                                        AS loans,
       SUM(f.default_flag)                             AS defaults,
       ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct
FROM fact_loans f
JOIN dim_grade g ON g.grade_id = f.grade_id
GROUP BY g.grade, g.risk_band
ORDER BY g.grade;

-- name: q3_default_by_income_band
SELECT i.income_band,
       COUNT(*)                                        AS loans,
       SUM(f.default_flag)                             AS defaults,
       ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct
FROM fact_loans f
JOIN dim_income_band i ON i.income_band_id = f.income_band_id
GROUP BY i.income_band, i.sort_order
ORDER BY i.sort_order;

-- name: q4_default_by_purpose
SELECT p.purpose,
       COUNT(*)                                        AS loans,
       SUM(f.default_flag)                             AS defaults,
       ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct,
       RANK() OVER (ORDER BY 1.0 * SUM(f.default_flag) / COUNT(*) DESC) AS risk_rank
FROM fact_loans f
JOIN dim_purpose p ON p.purpose_id = f.purpose_id
GROUP BY p.purpose
ORDER BY risk_rank;

-- name: q5_default_by_dti_band
SELECT CASE WHEN f.dti < 10 THEN '1) 0-10'
            WHEN f.dti < 20 THEN '2) 10-20'
            WHEN f.dti < 30 THEN '3) 20-30'
            ELSE '4) 30+' END                          AS dti_band,
       COUNT(*)                                        AS loans,
       SUM(f.default_flag)                             AS defaults,
       ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct
FROM fact_loans f
GROUP BY CASE WHEN f.dti < 10 THEN '1) 0-10'
              WHEN f.dti < 20 THEN '2) 10-20'
              WHEN f.dti < 30 THEN '3) 20-30'
              ELSE '4) 30+' END
ORDER BY dti_band;

-- name: q6_monthly_trend_lag
WITH monthly AS (
    SELECT d.year_month,
           COUNT(*)                                        AS loans,
           SUM(f.default_flag)                             AS defaults,
           ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct
    FROM fact_loans f
    JOIN dim_date d ON d.date_id = f.date_id
    GROUP BY d.year_month
)
SELECT year_month, loans, defaults, default_rate_pct,
       LAG(default_rate_pct) OVER (ORDER BY year_month)                       AS prev_month_rate,
       ROUND(default_rate_pct - LAG(default_rate_pct) OVER (ORDER BY year_month), 2) AS change_pts
FROM monthly
ORDER BY year_month;

-- name: q7_grade_income_drilldown
SELECT g.grade, i.income_band,
       COUNT(*)                                        AS loans,
       SUM(f.default_flag)                             AS defaults,
       ROUND(100.0 * SUM(f.default_flag) / COUNT(*), 2) AS default_rate_pct
FROM fact_loans f
JOIN dim_grade g        ON g.grade_id = f.grade_id
JOIN dim_income_band i  ON i.income_band_id = f.income_band_id
GROUP BY g.grade, i.income_band, i.sort_order
HAVING COUNT(*) >= 30
ORDER BY default_rate_pct DESC, g.grade, i.sort_order;

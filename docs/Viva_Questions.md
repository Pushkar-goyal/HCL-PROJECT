# Viva preparation (10 questions with model answers)

1. **What is default rate and how did you calculate it?** Defaulted loans / resolved loans x 100. Overall 15.18 % (2,906 of 19,140). "Current" loans are excluded because their outcome is unknown.
2. **Why did you exclude 'Current' loans?** They have not finished, so counting them as "not default" would understate risk.
3. **What data problems did you find and how did you fix them?** See reports/data_quality_log.csv: 150 duplicate loan_ids (kept first), 12,061 status codes standardised, 573 mixed-format dates parsed, 40 invalid loan amounts removed, 700 missing incomes imputed (median by home ownership, flagged), 20 invalid DTI replaced by median.
4. **Why remove extreme loan amounts instead of fixing them?** 5,000,000 or negative amounts cannot be corrected reliably (typo vs real); removal is logged.
5. **What is a star schema? Why use it?** One fact table (fact_loans) joined to dimension tables. It makes SQL simple and Power BI relationships clean and fast.
6. **How did you define risk bands?** From lender grade: A-B Low, C-D Medium, E-G High. Default rate rises steadily with grade, which supports the bands.
7. **Explain the LAG query.** q6 computes monthly default rate, then LAG() takes the previous month's rate over ORDER BY month so we can show the change in percentage points.
8. **How did you check Python, SQL and Power BI agree?** Test suite compares total loans, defaults and total funded between pandas and SQL (19,140 / 2,906); Power BI cards must show the same numbers.
9. **What would change for Oracle?** Data types (NUMBER, VARCHAR2), no DROP TABLE IF EXISTS, FETCH FIRST instead of LIMIT, load via SQL*Loader/SQL Developer.
10. **Limitations?** Data is synthetic; descriptive only (no ML); imputed income may slightly affect income-band results.

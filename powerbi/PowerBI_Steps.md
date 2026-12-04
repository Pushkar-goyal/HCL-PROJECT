# Power BI - Loan Default Risk Dashboard (click-by-click)

Power BI file (.pbix) can only be created inside Power BI Desktop, so follow these steps (about 30-40 min).
All data is in `data/clean/`.

## A. Load data
1. Open **Power BI Desktop** -> **Home -> Get data -> Text/CSV**.
2. Load these 6 files one by one (click **Transform Data** at the end if the preview looks wrong):
   `fact_loans.csv`, `dim_grade.csv`, `dim_purpose.csv`, `dim_home.csv`, `dim_income_band.csv`, `dim_date.csv`.
3. In Power Query check types: `loan_amount`, `annual_income`, `dti`, `int_rate` = Decimal; `default_flag`, `*_id` = Whole number; `dim_date[full_date]` = **Date**. Click **Close & Apply**.

## B. Model (star schema)
1. Go to **Model view**. Create these relationships (many-to-one, single direction, from fact to dim):
   - `fact_loans[grade_id]` -> `dim_grade[grade_id]`
   - `fact_loans[purpose_id]` -> `dim_purpose[purpose_id]`
   - `fact_loans[home_id]` -> `dim_home[home_id]`
   - `fact_loans[income_band_id]` -> `dim_income_band[income_band_id]`
   - `fact_loans[date_id]` -> `dim_date[date_id]`
2. Select `dim_date` -> **Table tools -> Mark as date table** -> choose `full_date`.
3. Select `dim_income_band[income_band]` -> **Column tools -> Sort by column** -> `sort_order`.

## C. DAX measures (Modeling -> New measure; create them in `fact_loans`)
```DAX
Total Loans = COUNTROWS(fact_loans)
-- Counts every resolved loan.

Defaulted Loans = SUM(fact_loans[default_flag])
-- Number of loans that ended in default.

Default Rate % = DIVIDE([Defaulted Loans], [Total Loans], 0) * 100
-- Share of loans that defaulted, in percent.

Total Funded = SUM(fact_loans[loan_amount])
-- Total money lent.

Amount at Default = CALCULATE(SUM(fact_loans[loan_amount]), fact_loans[default_flag] = 1)
-- Money lent on loans that defaulted (exposure).

Avg Loan Amount = AVERAGE(fact_loans[loan_amount])
-- Average ticket size.

Avg Interest Rate = AVERAGE(fact_loans[int_rate])
-- Average interest rate charged.

Default Rate vs Overall = [Default Rate %] - CALCULATE([Default Rate %], ALL(fact_loans))
-- Points above (+) or below (-) the portfolio average; used for colouring.

Prev Month Default Rate = CALCULATE([Default Rate %], DATEADD(dim_date[full_date], -1, MONTH))
-- Default rate of the previous month (trend comparison).
```
Optional calculated column in `dim_grade`: `Risk Band` already exists (A-B Low, C-D Medium, E-G High).

## D. Report layout (3 pages) - formatting tips: font Segoe UI 10+, white background, **Red = high risk, Blue = normal**, max 2-3 colours, titles on every visual, data labels ON.

### Page 1 - Overview
| Question | Visual |
|---|---|
| Headline numbers | 4-5 **Card** visuals: Total Loans, Defaulted Loans, Default Rate %, Total Funded, Amount at Default |
| Is risk rising? | **Line chart**: Axis = `dim_date[year_month]`, Values = Default Rate % |
| Which grade is worst? | **Clustered column**: Axis = `dim_grade[grade]`, Values = Default Rate % |
Slicers: `dim_date[year]`, `dim_grade[risk_band]`, `dim_home[home_ownership]`.

### Page 2 - Segments (Grade / Income / Purpose)
| Question | Visual |
|---|---|
| Default by income band | **Column chart**: `dim_income_band[income_band]` vs Default Rate % |
| Default by purpose | **Bar chart** sorted descending by Default Rate % |
| Grade x income hot-spots | **Matrix**: Rows = grade, Columns = income band, Values = Default Rate % + **Conditional formatting -> Background colour** (white -> red) |
Slicers: grade, purpose, income band.

### Page 3 - Risk bands & drill-through
- **Donut**: Total Loans by `dim_grade[risk_band]`.
- **Table**: risk_band, Total Loans, Default Rate %, Amount at Default.
- **Drill-down (3 required)**:
  1. Risk band -> Grade (add both to a column chart Axis and enable drill mode, or use a hierarchy `risk_band > grade`).
  2. Income band -> Purpose (hierarchy).
  3. Year -> Quarter -> Month (hierarchy from `dim_date`).
- **Drill-through page** "Loan details": add a table with `loan_id, loan_amount, int_rate, dti, grade` and drop `dim_purpose[purpose]` into **Drill-through fields**; right-click a purpose bar -> Drill through.

## E. Reconcile before submission (acceptance criteria)
With no slicers selected, the cards must show **Total Loans = 19,140, Defaulted = 2,906, Default Rate = 15.18 %**.
These equal the Python (`reports/kpis.json`) and SQL (`reports/sql_results/q1_overall_kpis.csv`) results. Take a screenshot of all three for your report.

Save as `powerbi/Loan_Default_Dashboard.pbix`.

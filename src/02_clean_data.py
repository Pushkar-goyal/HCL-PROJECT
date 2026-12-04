"""Step 2 - Clean raw loans and build star-schema CSVs.

Reads : data/raw/loans_raw.csv
Writes: data/clean/loans_clean.csv (flat, for Streamlit / Excel)
        data/clean/fact_loans.csv + dim_*.csv (star schema, for SQL / Power BI)
        data/clean/loans_unresolved.csv (loans still running - outcome unknown)
        reports/data_quality_log.csv  (issue, rule_applied, rows_affected)

No row is dropped silently: every fix / removal is counted in the log.
"""
from pathlib import Path
import pandas as pd
from data_cleaning import RISK_BAND, clean_loans

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "loans_raw.csv"
CLEAN = ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)
(ROOT / "reports").mkdir(exist_ok=True)

df, unresolved, log = clean_loans(pd.read_csv(RAW))
unresolved.to_csv(CLEAN / "loans_unresolved.csv", index=False)
df.to_csv(CLEAN / "loans_clean.csv", index=False)

# ---- star schema ----------------------------------------------------------
dim_grade = pd.DataFrame({"grade": list("ABCDEFG")})
dim_grade["grade_id"] = range(1, 8)
dim_grade["risk_band"] = dim_grade["grade"].map(RISK_BAND)
dim_purpose = pd.DataFrame({"purpose": sorted(df["purpose"].unique())})
dim_purpose.insert(0, "purpose_id", range(1, len(dim_purpose) + 1))
dim_home = pd.DataFrame({"home_ownership": sorted(df["home_ownership"].unique())})
dim_home.insert(0, "home_id", range(1, len(dim_home) + 1))
dim_inc = pd.DataFrame({"income_band": ["<30k", "30k-60k", "60k-100k", "100k+"]})
dim_inc.insert(0, "income_band_id", range(1, 5))
dim_inc["sort_order"] = dim_inc["income_band_id"]
d = pd.to_datetime(df["issue_date"]).drop_duplicates().sort_values()
dim_date = pd.DataFrame({"full_date": d.dt.strftime("%Y-%m-%d")})
dim_date["date_id"] = d.dt.strftime("%Y%m%d").astype(int).values
dim_date["year"] = d.dt.year.values
dim_date["month"] = d.dt.month.values
dim_date["quarter"] = d.dt.quarter.values
dim_date["year_month"] = d.dt.strftime("%Y-%m").values
dim_date = dim_date[["date_id", "full_date", "year", "month", "quarter", "year_month"]]

fact = (df.merge(dim_grade[["grade", "grade_id"]], on="grade")
          .merge(dim_purpose, on="purpose")
          .merge(dim_home, on="home_ownership")
          .merge(dim_inc[["income_band", "income_band_id"]], on="income_band"))
fact["date_id"] = pd.to_datetime(fact["issue_date"]).dt.strftime("%Y%m%d").astype(int)
fact = fact[["loan_id", "customer_id", "loan_amount", "term_months", "int_rate", "annual_income",
             "dti", "emp_length", "state", "grade_id", "purpose_id", "home_id", "income_band_id",
             "date_id", "default_flag", "income_imputed"]].sort_values("loan_id")

for name, t in [("fact_loans", fact), ("dim_grade", dim_grade), ("dim_purpose", dim_purpose),
                ("dim_home", dim_home), ("dim_income_band", dim_inc), ("dim_date", dim_date)]:
    t.to_csv(CLEAN / f"{name}.csv", index=False)

log.to_csv(ROOT / "reports" / "data_quality_log.csv", index=False)
print(log.to_string(index=False))

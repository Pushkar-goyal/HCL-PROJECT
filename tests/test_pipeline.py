"""Step 5 - Pipeline tests. Run:  python tests/test_pipeline.py
Prints PASS/FAIL per test and saves reports/test_results.csv
"""
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
fact = pd.read_csv(CLEAN / "fact_loans.csv")
flat = pd.read_csv(CLEAN / "loans_clean.csv")
con = sqlite3.connect(ROOT / "data" / "loans.db")
results = []


def check(name, cond, detail=""):
    results.append({"test": name, "result": "PASS" if cond else "FAIL", "detail": detail})


check("No duplicate loan_id", not flat["loan_id"].duplicated().any(), f"{flat['loan_id'].duplicated().sum()} duplicates")
req = ["loan_id", "loan_amount", "annual_income", "dti", "grade", "purpose", "loan_status", "issue_date", "default_flag"]
check("No missing required fields", flat[req].notna().all().all(), f"nulls={int(flat[req].isna().sum().sum())}")
check("loan_amount in 500-40,000", flat["loan_amount"].between(500, 40000).all())
check("dti in 0-60", flat["dti"].between(0, 60).all())
check("annual_income > 0", (flat["annual_income"] > 0).all())
check("default_flag only 0/1", set(flat["default_flag"].unique()) <= {0, 1})
check("loan_status has only 'Fully Paid' / 'Default'", set(flat["loan_status"].unique()) == {"Fully Paid", "Default"})
check("grade in A-G", set(flat["grade"].unique()) <= set("ABCDEFG"))

py_total, py_def = len(flat), int(flat["default_flag"].sum())
sql_total, sql_def = con.execute("SELECT COUNT(*), SUM(default_flag) FROM fact_loans").fetchone()
check("Python total loans == SQL total loans", py_total == sql_total, f"python={py_total}, sql={sql_total}")
check("Python default count == SQL default count", py_def == sql_def, f"python={py_def}, sql={sql_def}")
sql_amt = con.execute("SELECT SUM(loan_amount) FROM fact_loans").fetchone()[0]
check("Python total funded == SQL total funded", abs(flat["loan_amount"].sum() - sql_amt) < 0.01)
check("Fact rows == flat rows", len(fact) == len(flat))

for dim, key in [("dim_grade", "grade_id"), ("dim_purpose", "purpose_id"), ("dim_home", "home_id"),
                 ("dim_income_band", "income_band_id"), ("dim_date", "date_id")]:
    orphans = con.execute(
        f"SELECT COUNT(*) FROM fact_loans f LEFT JOIN {dim} d ON d.{key}=f.{key} WHERE d.{key} IS NULL").fetchone()[0]
    check(f"Every fact row has a matching {dim} row", orphans == 0, f"orphans={orphans}")

# acceptance criteria from project sheet
gr = flat.groupby("grade")["default_flag"].mean()
check("Default rate by grade is monotonic (A<B<...<G)", gr.is_monotonic_increasing)
check("Default-rate-by-grade query (SQL) matches pandas", all(
    abs(r[1] - round(gr[r[0]] * 100, 2)) < 0.01 for r in con.execute(
        "SELECT g.grade, ROUND(100.0*SUM(default_flag)/COUNT(*),2) FROM fact_loans f "
        "JOIN dim_grade g ON g.grade_id=f.grade_id GROUP BY g.grade")))

out = pd.DataFrame(results)
(ROOT / "reports").mkdir(exist_ok=True)
out.to_csv(ROOT / "reports" / "test_results.csv", index=False)
for r in results:
    print(f"{r['result']}  {r['test']}  {r['detail']}")
print(f"\n{(out.result == 'PASS').sum()}/{len(out)} tests passed")
raise SystemExit(0 if (out.result == "PASS").all() else 1)

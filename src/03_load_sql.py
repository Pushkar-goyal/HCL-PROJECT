"""Step 3 - Build SQLite DB from sql/schema.sql, load clean CSVs, run every query in sql/queries.sql.

Writes: data/loans.db and reports/sql_results/<query_name>.csv
"""
from pathlib import Path
import re
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "loans.db"
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "reports" / "sql_results"
OUT.mkdir(parents=True, exist_ok=True)

if DB.exists():
    DB.unlink()
con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")
con.executescript((ROOT / "sql" / "schema.sql").read_text())

# dimensions first, then fact (foreign keys)
for t in ["dim_grade", "dim_purpose", "dim_home", "dim_income_band", "dim_date", "fact_loans"]:
    df = pd.read_csv(CLEAN / f"{t}.csv")
    df.to_sql(t, con, if_exists="append", index=False)
    print(f"loaded {t}: {len(df):,} rows")
con.commit()

text = (ROOT / "sql" / "queries.sql").read_text()
parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.M)
for name, body in zip(parts[1::2], parts[2::2]):
    res = pd.read_sql_query(body.strip().rstrip(";"), con)
    res.to_csv(OUT / f"{name}.csv", index=False)
    print(f"\n--- {name} ({len(res)} rows)")
    print(res.head(8).to_string(index=False))
con.close()

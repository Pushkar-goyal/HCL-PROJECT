"""Step 1 - Generate a synthetic (but realistic) loan dataset with deliberate data-quality problems.

Fixed seed -> same file every run.
Output: data/raw/loans_raw.csv

Injected problems (so that cleaning has real work to do):
  * duplicate rows (same loan_id)
  * missing annual_income and emp_length
  * extreme / invalid loan amounts (negative, 5,000,000 typo)
  * inconsistent loan_status codes ('Fully Paid', 'FP', 'charged off', 'CO', 'D' ...)
  * inconsistent purpose text (case / extra spaces)
  * mixed date formats (YYYY-MM-DD and DD-MM-YYYY)
  * invalid dti (negative)

To use a REAL dataset (e.g. Kaggle LendingClub) instead: build a CSV with the same
column names and save it as data/raw/loans_raw.csv - the rest of the pipeline works unchanged.
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
N = 20000
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(SEED)

grades = list("ABCDEFG")
grade = rng.choice(grades, N, p=[.18, .27, .25, .15, .09, .04, .02])
base_pd = {"A": .04, "B": .08, "C": .14, "D": .21, "E": .29, "F": .37, "G": .45}
base_rate = {"A": 7, "B": 10, "C": 13, "D": 16, "E": 19, "F": 22, "G": 25}

purposes = ["debt_consolidation", "credit_card", "home_improvement", "small_business",
            "car", "medical", "education", "wedding", "vacation", "other"]
purpose_p = [.30, .20, .12, .08, .08, .06, .05, .03, .03, .05]
purpose_adj = {"debt_consolidation": .01, "credit_card": 0.0, "home_improvement": -.02,
               "small_business": .06, "car": -.02, "medical": .03, "education": .01,
               "wedding": -.03, "vacation": .02, "other": .01}
purpose = rng.choice(purposes, N, p=purpose_p)

income = np.clip(rng.lognormal(11.0, 0.5, N), 12000, 400000).round(0)
loan_amount = np.clip((rng.gamma(4, 3500, N) / 500).round() * 500, 1000, 40000)
dti = np.clip(rng.normal(18, 8, N), 2, 45).round(2)
term = rng.choice([36, 60], N, p=[.7, .3])
int_rate = np.array([base_rate[g] for g in grade]) + rng.normal(0, 1.0, N)
home = rng.choice(["RENT", "MORTGAGE", "OWN"], N, p=[.45, .42, .13])
emp_length = rng.choice(["<1 year", "1-3 years", "4-6 years", "7-9 years", "10+ years"], N,
                        p=[.10, .25, .25, .15, .25])
states = rng.choice(["UP", "DL", "MH", "KA", "TN", "GJ", "RJ", "WB"], N)

p_default = (np.array([base_pd[g] for g in grade])
             + np.array([purpose_adj[p] for p in purpose])
             + 0.004 * (dti - 18)
             - 0.0000009 * (income - 60000)
             + np.where(term == 60, 0.03, 0))
p_default = np.clip(p_default, 0.01, 0.75)
defaulted = rng.random(N) < p_default
current = rng.random(N) < 0.04          # 4% loans still running -> outcome unknown

fully_paid_codes = ["Fully Paid", "Fully Paid", "fully paid", "FP", "Paid"]
default_codes = ["Charged Off", "Default", "charged off", "CO", "D"]
status = []
for d, c in zip(defaulted, current):
    if c:
        status.append("Current")
    elif d:
        status.append(rng.choice(default_codes))
    else:
        status.append(rng.choice(fully_paid_codes))

issue = pd.to_datetime("2019-01-01") + pd.to_timedelta(rng.integers(0, 1461, N), unit="D")
issue_str = issue.strftime("%Y-%m-%d").to_numpy().astype(object)
alt = rng.random(N) < 0.03                      # 3% in DD-MM-YYYY
issue_str[alt] = issue[alt].strftime("%d-%m-%Y")

df = pd.DataFrame({
    "loan_id": [f"L{i:06d}" for i in range(1, N + 1)],
    "customer_id": [f"C{rng.integers(1, 15000):05d}" for _ in range(N)],
    "loan_amount": loan_amount,
    "term_months": term,
    "int_rate": int_rate.round(2),
    "grade": grade,
    "purpose": purpose,
    "annual_income": income,
    "emp_length": emp_length,
    "home_ownership": home,
    "dti": dti,
    "state": states,
    "issue_date": issue_str,
    "loan_status": status,
})

# ---------- inject data-quality problems ----------
idx = rng.permutation(N)
df.loc[idx[:int(.035 * N)], "annual_income"] = np.nan            # missing income
df.loc[idx[1000:1000 + int(.04 * N)], "emp_length"] = np.nan     # missing emp_length
df.loc[idx[2000:2030], "loan_amount"] = 5_000_000                # extreme typo
df.loc[idx[2030:2040], "loan_amount"] = -1500                    # negative
df.loc[idx[3000:3020], "dti"] = -5                               # invalid dti
noisy = idx[4000:4000 + int(.05 * N)]
df.loc[noisy, "purpose"] = df.loc[noisy, "purpose"].map(lambda s: "  " + s.upper() + " ")
dups = df.sample(150, random_state=SEED)
df = pd.concat([df, dups], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)

out = ROOT / "data" / "raw" / "loans_raw.csv"
df.to_csv(out, index=False)
print(f"Saved {len(df):,} rows -> {out}")

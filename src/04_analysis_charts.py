"""Step 4 - KPIs (reports/kpis.json) and 4 charts (reports/charts/*.png) from the cleaned data."""
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
df = pd.read_csv(ROOT / "data" / "clean" / "loans_clean.csv")
CH = ROOT / "reports" / "charts"
CH.mkdir(parents=True, exist_ok=True)


def rate(g):
    """Default rate in % = defaults / loans * 100 (only resolved loans are in this file)."""
    return g["default_flag"].mean() * 100


# ---- KPIs --------------------------------------------------------------
by_grade = df.groupby("grade").apply(rate, include_groups=False)
by_purpose = df.groupby("purpose").apply(rate, include_groups=False).sort_values(ascending=False)
inc_order = ["<30k", "30k-60k", "60k-100k", "100k+"]
by_income = df.groupby("income_band").apply(rate, include_groups=False).reindex(inc_order)
by_risk = df.groupby("risk_band").apply(rate, include_groups=False).reindex(["Low", "Medium", "High"])

kpis = {
    "total_loans": int(len(df)),
    "defaulted_loans": int(df["default_flag"].sum()),
    "default_rate_pct": round(rate(df), 2),
    "total_funded": float(df["loan_amount"].sum()),
    "amount_at_default": float(df.loc[df.default_flag == 1, "loan_amount"].sum()),
    "avg_loan_amount": round(float(df["loan_amount"].mean()), 2),
    "default_rate_by_grade": by_grade.round(2).to_dict(),
    "default_rate_by_income_band": by_income.round(2).to_dict(),
    "default_rate_by_purpose": by_purpose.round(2).to_dict(),
    "default_rate_by_risk_band": by_risk.round(2).to_dict(),
}
(ROOT / "reports" / "kpis.json").write_text(json.dumps(kpis, indent=2))
print(json.dumps({k: v for k, v in kpis.items() if not isinstance(v, dict)}, indent=2))

# ---- Charts ------------------------------------------------------------
# Assumption: default rate is measured on resolved loans only (status 'Current' excluded).
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
BLUE, RED = "#2563a8", "#c0392b"

# 1. monthly trend
m = df.groupby("issue_month").apply(rate, include_groups=False)
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.plot(m.index, m.values, color=BLUE, lw=1.6)
ax.axhline(kpis["default_rate_pct"], color="grey", ls="--", lw=1, label=f"Overall {kpis['default_rate_pct']}%")
ax.set_xticks(range(0, len(m), 6)); ax.set_xticklabels(m.index[::6], rotation=45)
ax.set_title("Monthly default rate (by loan issue month)")
ax.set_xlabel("Issue month"); ax.set_ylabel("Default rate (%)"); ax.legend()
fig.tight_layout(); fig.savefig(CH / "01_monthly_trend.png", dpi=150); plt.close(fig)

# 2. by grade
fig, ax = plt.subplots(figsize=(7, 4.2))
bars = ax.bar(by_grade.index, by_grade.values, color=[BLUE if v < 20 else RED for v in by_grade.values])
ax.bar_label(bars, fmt="%.1f%%", padding=2)
ax.set_title("Default rate by loan grade")
ax.set_xlabel("Grade (A = best)"); ax.set_ylabel("Default rate (%)")
fig.tight_layout(); fig.savefig(CH / "02_by_grade.png", dpi=150); plt.close(fig)

# 3. by income band
fig, ax = plt.subplots(figsize=(7, 4.2))
bars = ax.bar(by_income.index, by_income.values, color=BLUE)
ax.bar_label(bars, fmt="%.1f%%", padding=2)
ax.set_title("Default rate by annual income band")
ax.set_xlabel("Annual income band"); ax.set_ylabel("Default rate (%)")
fig.tight_layout(); fig.savefig(CH / "03_by_income_band.png", dpi=150); plt.close(fig)

# 4. problem area: purposes
p = by_purpose.sort_values()
fig, ax = plt.subplots(figsize=(8, 4.8))
bars = ax.barh(p.index, p.values, color=[RED if v == p.max() else BLUE for v in p.values])
ax.bar_label(bars, fmt="%.1f%%", padding=2)
ax.set_title("Problem area: default rate by loan purpose")
ax.set_xlabel("Default rate (%)"); ax.set_ylabel("Loan purpose")
fig.tight_layout(); fig.savefig(CH / "04_by_purpose.png", dpi=150); plt.close(fig)
print("Saved 4 charts in reports/charts/")

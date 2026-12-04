"""Step 7 - Build notebooks/Analysis.ipynb (markdown cell before every code cell), then run its code to verify."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent

cells = [
("md", "# Loan Default Analysis - Notebook\nObjective: find **where defaults come from** (grade, income, purpose, DTI, time) so risk bands can be defined.\nRun from the project root or from `notebooks/`."),
("md", "## 1. Load cleaned data\nWe use `loans_clean.csv` (output of `src/02_clean_data.py`). Only *resolved* loans (Fully Paid / Default) are present, so default rate = mean of `default_flag`."),
("code", "import pandas as pd\nimport matplotlib.pyplot as plt\nfrom pathlib import Path\nROOT = Path.cwd() if (Path.cwd()/'data').exists() else Path.cwd().parent\ndf = pd.read_csv(ROOT/'data'/'clean'/'loans_clean.csv')\nprint(df.shape)\ndf.head()"),
("md", "## 2. Overall KPIs\nTotal loans, defaults, default rate (%) and money lost to default."),
("code", "total = len(df); d = int(df.default_flag.sum())\nprint('Total loans      :', total)\nprint('Defaulted loans  :', d)\nprint('Default rate     : %.2f%%' % (d/total*100))\nprint('Amount at default: %.1f M' % (df.loc[df.default_flag==1,'loan_amount'].sum()/1e6))"),
("md", "## 3. Default rate by grade\nGrade is the lender's own risk score - we expect the default rate to rise steadily from A to G. This also justifies the risk bands: **A-B = Low, C-D = Medium, E-G = High**."),
("code", "g = df.groupby('grade').default_flag.agg(['count','sum','mean']).rename(columns={'count':'loans','sum':'defaults','mean':'rate'})\ng['rate'] = (g['rate']*100).round(2)\ng"),
("md", "## 4. Default rate by income band\nLower income borrowers should be riskier. We check whether that holds."),
("code", "order = ['<30k','30k-60k','60k-100k','100k+']\ninc = (df.groupby('income_band').default_flag.mean()*100).reindex(order).round(2)\ninc.plot(kind='bar', title='Default rate (%) by income band', xlabel='Income band', ylabel='Default rate (%)')\nplt.show(); inc"),
("md", "## 5. Default rate by purpose (problem area)\nWhich purposes carry the most risk?"),
("code", "pur = (df.groupby('purpose').default_flag.mean()*100).sort_values(ascending=False).round(2)\npur.plot(kind='barh', title='Default rate (%) by purpose', xlabel='Default rate (%)', ylabel='Purpose').invert_yaxis()\nplt.show(); pur"),
("md", "## 6. DTI band and monthly trend\nHigher debt-to-income should raise default risk; the monthly trend shows whether risk is stable over time."),
("code", "dti = (df.groupby('dti_band').default_flag.mean()*100).reindex(['0-10','10-20','20-30','30+']).round(2)\nprint(dti)\nm = df.groupby('issue_month').default_flag.mean()*100\nm.plot(title='Monthly default rate (%)', xlabel='Issue month', ylabel='Default rate (%)'); plt.show()"),
("md", "## 7. Insights and recommendations\nPrinted from the data so every number is real (nothing typed by hand)."),
("code", "worst_g = g.rate.idxmax(); best_g = g.rate.idxmin()\nprint(f\"1. Grade {worst_g} defaults at {g.rate.max()}% vs {g.rate.min()}% for grade {best_g} -> {g.rate.max()/g.rate.min():.1f}x riskier. Tighten approval / price grades E-G higher.\")\nprint(f\"2. Income <30k defaults at {inc['<30k']}% vs {inc['100k+']}% for 100k+ -> add an income check for low-income applicants.\")\nprint(f\"3. Riskiest purpose is '{pur.index[0]}' at {pur.iloc[0]}% (lowest: '{pur.index[-1]}' at {pur.iloc[-1]}%) -> stricter underwriting for it.\")\nprint(f\"4. DTI 30+ defaults at {dti['30+']}% vs {dti['0-10']}% for DTI 0-10 -> cap DTI.\")"),
]

nb_cells = []
for kind, src in cells:
    lines = src.split("\n")
    lines = [l + "\n" for l in lines[:-1]] + [lines[-1]]
    if kind == "md":
        nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": lines})
    else:
        nb_cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": lines})

nb = {"cells": nb_cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                      "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
out = ROOT / "notebooks" / "Analysis.ipynb"
out.write_text(json.dumps(nb, indent=1))
print("Saved", out)

# ---- verify: run all code cells in order -----------------------------------
import os, matplotlib
matplotlib.use("Agg")
os.chdir(ROOT / "notebooks")
ns = {}
for kind, src in cells:
    if kind == "code":
        exec(compile(src, "nb", "exec"), ns)
print("Notebook code executed OK")

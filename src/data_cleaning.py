"""Reusable loan-data validation and cleaning for the pipeline and dashboard."""
import numpy as np
import pandas as pd

RAW_COLUMNS = [
    "loan_id",
    "customer_id",
    "loan_amount",
    "term_months",
    "int_rate",
    "grade",
    "purpose",
    "annual_income",
    "emp_length",
    "home_ownership",
    "dti",
    "state",
    "issue_date",
    "loan_status",
]
RISK_BAND = {
    "A": "Low",
    "B": "Low",
    "C": "Medium",
    "D": "Medium",
    "E": "High",
    "F": "High",
    "G": "High",
}


def clean_loans(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return resolved loans, unresolved loans, and a row-counted quality log."""
    missing_columns = sorted(set(RAW_COLUMNS) - set(raw.columns))
    if missing_columns:
        raise ValueError(
            "CSV is missing required columns: " + ", ".join(missing_columns)
        )
    if raw.empty:
        raise ValueError("CSV has no data rows.")

    df = raw[RAW_COLUMNS].copy()
    log = []

    def add(issue: str, rule: str, rows_affected: int) -> None:
        log.append(
            {
                "issue": issue,
                "rule_applied": rule,
                "rows_affected": int(rows_affected),
            }
        )

    add("Raw rows read", "None - starting point", len(df))

    for column in ("loan_id", "grade", "purpose", "home_ownership", "issue_date", "loan_status"):
        df[column] = df[column].astype("string").str.strip()
        if df[column].isna().any() or df[column].eq("").any():
            raise ValueError(f"Required column '{column}' contains blank values.")

    df["loan_id"] = df["loan_id"].astype(str)
    df["home_ownership"] = df["home_ownership"].str.upper()
    duplicates = int(df.duplicated("loan_id").sum())
    df = df.drop_duplicates("loan_id", keep="first").copy()
    add("Duplicate loan_id", "Keep first occurrence, drop the rest", duplicates)

    before_purpose = df["purpose"].copy()
    df["purpose"] = df["purpose"].str.lower()
    add(
        "Inconsistent purpose text (case/spaces)",
        "strip() + lower()",
        int((before_purpose != df["purpose"]).sum()),
    )

    grade_before = df["grade"].copy()
    df["grade"] = df["grade"].str.upper()
    invalid_grades = sorted(set(df.loc[~df["grade"].isin(list("ABCDEFG")), "grade"]))
    if invalid_grades:
        raise ValueError("Unknown grade values: " + ", ".join(invalid_grades))

    status_map = {
        "fully paid": "Fully Paid",
        "fp": "Fully Paid",
        "paid": "Fully Paid",
        "charged off": "Default",
        "default": "Default",
        "co": "Default",
        "d": "Default",
        "current": "Current",
    }
    original_status = df["loan_status"].copy()
    status = df["loan_status"].str.lower().map(status_map)
    unknown_statuses = sorted(set(original_status[status.isna()]))
    if unknown_statuses:
        raise ValueError(
            "Unknown loan_status values: " + ", ".join(unknown_statuses)
        )
    df["loan_status"] = status
    add(
        "Inconsistent loan_status codes (FP, CO, D, charged off ...)",
        "Map to Fully Paid / Default / Current",
        int((status != original_status).sum()),
    )
    add(
        "Inconsistent grade casing",
        "Convert grade values to uppercase",
        int((grade_before != df["grade"]).sum()),
    )

    dates = df["issue_date"]
    iso_dates = pd.to_datetime(dates, format="%Y-%m-%d", errors="coerce")
    dmy_dates = pd.to_datetime(dates, format="%d-%m-%Y", errors="coerce")
    parsed_dates = iso_dates.fillna(dmy_dates)
    if parsed_dates.isna().any():
        raise ValueError(
            f"Could not parse {int(parsed_dates.isna().sum())} issue_date value(s). "
            "Use YYYY-MM-DD or DD-MM-YYYY."
        )
    df["issue_date"] = parsed_dates
    add("Mixed date format (DD-MM-YYYY)", "Parse both formats -> ISO date", int(iso_dates.isna().sum()))

    for column in ("loan_amount", "annual_income", "dti", "term_months", "int_rate"):
        df[column] = pd.to_numeric(df[column], errors="coerce")

    invalid_amount = df["loan_amount"].isna() | ~df["loan_amount"].between(500, 40000)
    add(
        "Invalid / missing loan_amount (valid range 500-40,000)",
        "Remove row (cannot be corrected reliably)",
        int(invalid_amount.sum()),
    )
    df = df.loc[~invalid_amount].copy()
    if df.empty:
        raise ValueError("No rows remain after removing invalid loan amounts.")

    invalid_dti = df["dti"].isna() | (df["dti"] < 0) | (df["dti"] > 60)
    df.loc[invalid_dti, "dti"] = np.nan
    dti_median = df["dti"].median()
    if pd.isna(dti_median):
        raise ValueError("DTI has no valid values to use for imputation.")
    df["dti"] = df["dti"].fillna(dti_median)
    add(
        "Invalid dti (<0, >60, or missing)",
        f"Replace with overall median ({dti_median:.2f})",
        int(invalid_dti.sum()),
    )

    missing_income = df["annual_income"].isna() | (df["annual_income"] <= 0)
    df["income_imputed"] = missing_income.astype(int)
    df.loc[missing_income, "annual_income"] = np.nan
    income_medians = df.groupby("home_ownership")["annual_income"].transform("median")
    global_income_median = df["annual_income"].median()
    if pd.isna(global_income_median):
        raise ValueError("Annual income has no valid values to use for imputation.")
    df["annual_income"] = df["annual_income"].fillna(income_medians).fillna(global_income_median)
    add(
        "Missing / non-positive annual_income",
        "Fill with home_ownership median, then overall median; flag income_imputed=1",
        int(missing_income.sum()),
    )

    missing_employment = df["emp_length"].isna() | df["emp_length"].astype(str).str.strip().eq("")
    df["emp_length"] = df["emp_length"].astype("string").str.strip()
    df["emp_length"] = df["emp_length"].fillna("Unknown").replace("", "Unknown")
    add("Missing emp_length", "Fill with 'Unknown'", int(missing_employment.sum()))

    current = df["loan_status"] == "Current"
    unresolved = df.loc[current].copy()
    add(
        "Loans with status 'Current' (outcome unknown)",
        "Excluded from default analysis; saved in loans_unresolved.csv",
        int(current.sum()),
    )
    df = df.loc[~current].copy()
    if df.empty:
        raise ValueError("No resolved loans remain after excluding 'Current' loans.")

    df["default_flag"] = (df["loan_status"] == "Default").astype(int)
    df["risk_band"] = df["grade"].map(RISK_BAND)
    df["income_band"] = pd.cut(
        df["annual_income"],
        [0, 30000, 60000, 100000, np.inf],
        labels=["<30k", "30k-60k", "60k-100k", "100k+"],
        right=False,
    ).astype(str)
    df["dti_band"] = pd.cut(
        df["dti"],
        [-1, 10, 20, 30, 100],
        labels=["0-10", "10-20", "20-30", "30+"],
        right=False,
    ).astype(str)
    df["issue_year"] = df["issue_date"].dt.year
    df["issue_month"] = df["issue_date"].dt.to_period("M").astype(str)
    df["issue_date"] = df["issue_date"].dt.strftime("%Y-%m-%d")
    df = df.sort_values("loan_id").reset_index(drop=True)
    unresolved["issue_date"] = unresolved["issue_date"].dt.strftime("%Y-%m-%d")
    add("Clean rows written", "Final analysis dataset", len(df))

    return df, unresolved.reset_index(drop=True), pd.DataFrame(log)

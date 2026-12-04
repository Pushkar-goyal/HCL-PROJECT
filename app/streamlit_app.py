"""Step 6 - Streamlit dashboard.  Run:  streamlit run app/streamlit_app.py"""
import hashlib
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from data_cleaning import RAW_COLUMNS, clean_loans

st.set_page_config(page_title="Loan Default Risk Dashboard", layout="wide")

RAW_SAMPLE = ROOT / "data" / "raw" / "loans_raw.csv"
CLEAN_SAMPLE = ROOT / "data" / "clean" / "loans_clean.csv"

@st.cache_data
def load_sample():
    return pd.read_csv(CLEAN_SAMPLE)


st.sidebar.header("Data")
uploaded_file = st.sidebar.file_uploader(
    "Upload loan data (CSV)",
    type=["csv"],
    help="Upload a raw loan CSV. It is cleaned in memory and does not replace project files.",
    key="loan_csv_upload",
)
st.sidebar.download_button(
    "Download sample CSV template",
    data=RAW_SAMPLE.read_bytes(),
    file_name="loan_data_template.csv",
    mime="text/csv",
)
st.sidebar.caption("Required columns: " + ", ".join(RAW_COLUMNS))

if uploaded_file is None:
    df = load_sample()
    source_label = "Project sample data"
    source_key = "sample"
else:
    try:
        uploaded_raw = pd.read_csv(uploaded_file)
        df, unresolved, upload_log = clean_loans(uploaded_raw)
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
        ValueError,
    ) as exc:
        st.error(f"Could not use this CSV: {exc}")
        st.stop()

    source_label = uploaded_file.name
    source_key = hashlib.sha256(uploaded_file.getvalue()).hexdigest()[:12]
    removed_rows = int(
        upload_log.loc[
            upload_log["issue"].str.startswith(("Duplicate", "Invalid / missing")),
            "rows_affected",
        ].sum()
    )
    st.sidebar.success(
        f"Loaded {len(df):,} resolved loans from {uploaded_file.name}."
    )
    st.sidebar.caption(
        f"{removed_rows:,} duplicate/invalid-amount rows removed; "
        f"{len(unresolved):,} current loans excluded."
    )
    with st.sidebar.expander("Cleaning details"):
        st.dataframe(
            upload_log,
            hide_index=True,
        )

st.title("Loan Default Analysis and Risk Dashboard")
st.caption(f"Data source: {source_label}")

# ---- sidebar filters ---------------------------------------------------
st.sidebar.header("Filters")
grade_options = sorted(df["grade"].unique())
purpose_options = sorted(df["purpose"].unique())
income_order = ["<30k", "30k-60k", "60k-100k", "100k+"]
income_options = [band for band in income_order if band in set(df["income_band"])]
year_options = sorted(df["issue_year"].unique())
grades = st.sidebar.multiselect(
    "Grade",
    grade_options,
    default=grade_options,
    key=f"grade_filter_{source_key}",
)
purposes = st.sidebar.multiselect(
    "Purpose",
    purpose_options,
    default=purpose_options,
    key=f"purpose_filter_{source_key}",
)
incomes = st.sidebar.multiselect(
    "Income band",
    income_options,
    default=income_options,
    key=f"income_filter_{source_key}",
)
years = st.sidebar.multiselect(
    "Issue year",
    year_options,
    default=year_options,
    key=f"year_filter_{source_key}",
)

f = df[df["grade"].isin(grades) & df["purpose"].isin(purposes)
       & df["income_band"].isin(incomes) & df["issue_year"].isin(years)]

if f.empty:
    st.warning("No loans match the selected filters.")
    st.stop()

# ---- 4 KPI tiles -------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total loans", f"{len(f):,}")
c2.metric("Defaulted loans", f"{int(f['default_flag'].sum()):,}")
c3.metric("Default rate", f"{f['default_flag'].mean() * 100:.2f}%")
c4.metric("Amount at default", f"{f.loc[f.default_flag == 1, 'loan_amount'].sum() / 1e6:.1f} M")

# ---- 3 charts ----------------------------------------------------------
left, mid, right = st.columns(3)
with left:
    st.subheader("Default rate by grade (%)")
    st.bar_chart(f.groupby("grade")["default_flag"].mean() * 100)
with mid:
    st.subheader("Default rate by income band (%)")
    st.bar_chart((f.groupby("income_band")["default_flag"].mean() * 100).reindex(income_order))
with right:
    st.subheader("Monthly default rate (%)")
    st.line_chart(f.groupby("issue_month")["default_flag"].mean() * 100)

st.subheader("Default rate by purpose (%)")
st.bar_chart((f.groupby("purpose")["default_flag"].mean() * 100).sort_values(ascending=False))

st.caption("Default rate = defaults / resolved loans. Current loans are excluded.")

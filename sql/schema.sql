-- Star schema for Loan Default Analysis (SQLite syntax, runs in src/03_load_sql.py)
--
-- WHAT MUST CHANGE FOR ORACLE
--   INTEGER            -> NUMBER(10)
--   TEXT               -> VARCHAR2(50)
--   REAL               -> NUMBER(12,2)
--   DROP TABLE IF EXISTS is not supported (use DROP TABLE x CASCADE CONSTRAINTS)
--   Load CSVs with SQL*Loader or SQL Developer "Import Data" instead of pandas.
--
-- ER (star): fact_loans --> dim_grade, dim_purpose, dim_home, dim_income_band, dim_date

DROP TABLE IF EXISTS fact_loans;
DROP TABLE IF EXISTS dim_grade;
DROP TABLE IF EXISTS dim_purpose;
DROP TABLE IF EXISTS dim_home;
DROP TABLE IF EXISTS dim_income_band;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_grade (
    grade_id    INTEGER PRIMARY KEY,
    grade       TEXT NOT NULL UNIQUE,
    risk_band   TEXT NOT NULL CHECK (risk_band IN ('Low','Medium','High'))
);

CREATE TABLE dim_purpose (
    purpose_id  INTEGER PRIMARY KEY,
    purpose     TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_home (
    home_id         INTEGER PRIMARY KEY,
    home_ownership  TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_income_band (
    income_band_id  INTEGER PRIMARY KEY,
    income_band     TEXT NOT NULL UNIQUE,
    sort_order      INTEGER NOT NULL
);

CREATE TABLE dim_date (
    date_id     INTEGER PRIMARY KEY,          -- yyyymmdd
    full_date   TEXT NOT NULL,
    year        INTEGER NOT NULL,
    month       INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    quarter     INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year_month  TEXT NOT NULL
);

CREATE TABLE fact_loans (
    loan_id         TEXT PRIMARY KEY,
    customer_id     TEXT NOT NULL,
    loan_amount     REAL NOT NULL CHECK (loan_amount BETWEEN 500 AND 40000),
    term_months     INTEGER NOT NULL CHECK (term_months IN (36, 60)),
    int_rate        REAL NOT NULL CHECK (int_rate > 0),
    annual_income   REAL NOT NULL CHECK (annual_income > 0),
    dti             REAL NOT NULL CHECK (dti BETWEEN 0 AND 60),
    emp_length      TEXT NOT NULL,
    state           TEXT NOT NULL,
    grade_id        INTEGER NOT NULL REFERENCES dim_grade(grade_id),
    purpose_id      INTEGER NOT NULL REFERENCES dim_purpose(purpose_id),
    home_id         INTEGER NOT NULL REFERENCES dim_home(home_id),
    income_band_id  INTEGER NOT NULL REFERENCES dim_income_band(income_band_id),
    date_id         INTEGER NOT NULL REFERENCES dim_date(date_id),
    default_flag    INTEGER NOT NULL CHECK (default_flag IN (0, 1)),
    income_imputed  INTEGER NOT NULL CHECK (income_imputed IN (0, 1))
);

CREATE INDEX idx_fact_grade   ON fact_loans(grade_id);
CREATE INDEX idx_fact_purpose ON fact_loans(purpose_id);
CREATE INDEX idx_fact_date    ON fact_loans(date_id);

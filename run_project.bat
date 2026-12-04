@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install Python 3 and add it to PATH.
    exit /b 1
)

if not exist "data\raw\loans_raw.csv" (
    echo No raw CSV found. Generating the sample dataset...
    python "src\01_generate_data.py"
    if errorlevel 1 goto :error
)

echo [1/6] Cleaning raw data...
python "src\02_clean_data.py"
if errorlevel 1 goto :error

echo [2/6] Loading SQLite and running SQL queries...
python "src\03_load_sql.py"
if errorlevel 1 goto :error

echo [3/6] Building KPIs and charts...
python "src\04_analysis_charts.py"
if errorlevel 1 goto :error

echo [4/6] Running pipeline tests...
python "tests\test_pipeline.py"
if errorlevel 1 goto :error

echo [5/6] Building and verifying the analysis notebook...
python "src\05_build_notebook.py"
if errorlevel 1 goto :error

echo [6/6] Building project documents...
python "src\06_build_docs.py"
if errorlevel 1 goto :error

echo Starting the dashboard at http://localhost:8501
echo Keep this window open while using the dashboard.
python -m streamlit run "app\streamlit_app.py" --server.headless false --server.port 8501
if errorlevel 1 goto :error
exit /b 0

:error
echo.
echo Project step failed. Check the error above and confirm requirements are installed:
echo python -m pip install -r requirements.txt
exit /b 1

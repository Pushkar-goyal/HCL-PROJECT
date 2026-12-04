#!/usr/bin/env bash
# Runs the whole pipeline. Windows: run the same python commands one by one in this order.
set -e
python src/01_generate_data.py
python src/02_clean_data.py
python src/03_load_sql.py
python src/04_analysis_charts.py
python tests/test_pipeline.py
python src/05_build_notebook.py
python src/06_build_docs.py
echo "Done. Now run:  streamlit run app/streamlit_app.py"

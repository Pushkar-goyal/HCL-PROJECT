"""Focused tests for the dashboard's CSV upload flow."""
from pathlib import Path
import sys
import unittest

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app" / "streamlit_app.py"
SAMPLE_RAW = ROOT / "data" / "raw" / "loans_raw.csv"


class DashboardUploadTests(unittest.TestCase):
    def test_uploaded_raw_csv_is_cleaned_and_used(self):
        app = AppTest.from_file(str(APP)).run(timeout=30)
        app.file_uploader[0].upload("new_loans.csv", SAMPLE_RAW.read_bytes()).run(timeout=30)

        self.assertFalse(app.exception)
        messages = [element.value for element in app.success]
        self.assertTrue(
            any("Loaded 19,140 resolved loans from new_loans.csv." in message for message in messages)
        )
        self.assertEqual(len(app.metric), 4)

    def test_invalid_csv_shows_missing_columns(self):
        app = AppTest.from_file(str(APP)).run(timeout=30)
        invalid_csv = b"loan_id,loan_status\n1,Fully Paid\n"
        app.file_uploader[0].upload("invalid.csv", invalid_csv).run(timeout=30)

        self.assertFalse(app.exception)
        self.assertTrue(
            any("CSV is missing required columns" in element.value for element in app.error)
        )


if __name__ == "__main__":
    unittest.main()

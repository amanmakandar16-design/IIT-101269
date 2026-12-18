import tempfile
import unittest
from pathlib import Path

import pandas as pd

import app


class UserDataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        data_dir = Path(self.temp_dir.name)
        app.USERS_FILE = data_dir / "users.csv"
        app.USERFILES_FILE = data_dir / "userfiles.csv"

    def test_registration_authenticates_without_storing_plaintext_password(self) -> None:
        userid = app.register_user("sample", "a-secret")

        self.assertEqual(app.authenticate_user("SAMPLE", "a-secret")["userid"], userid)
        self.assertIsNone(app.authenticate_user("sample", "incorrect"))
        users = pd.read_csv(app.USERS_FILE)
        self.assertNotIn("a-secret", users.to_csv(index=False))
        with self.assertRaisesRegex(ValueError, "already registered"):
            app.register_user("Sample", "another-secret")

    def test_upload_history_records_user_filename_and_timestamp(self) -> None:
        app.record_upload("user-123", "sales, 2026.csv")

        history = pd.read_csv(app.USERFILES_FILE)
        self.assertEqual(
            list(history.columns), ["userid", "csv_file_name", "uploaded_at"]
        )
        self.assertEqual(history.loc[0, "userid"], "user-123")
        self.assertEqual(history.loc[0, "csv_file_name"], "sales, 2026.csv")
        self.assertTrue(history.loc[0, "uploaded_at"])


if __name__ == "__main__":
    unittest.main()

import sqlite3
import unittest

import pandas as pd

from sql_runner import execute_query


class ExecuteQueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataframe = pd.DataFrame(
            {"product": ["Book", "Pen"], "price": [12, 3]}
        )

    def test_selects_from_uploaded_dataframe(self) -> None:
        result = execute_query(
            self.dataframe,
            "SELECT product FROM data WHERE price > 5",
        )

        self.assertEqual(result.to_dict(orient="records"), [{"product": "Book"}])

    def test_rejects_database_changes(self) -> None:
        with self.assertRaises((pd.errors.DatabaseError, sqlite3.Error)):
            execute_query(self.dataframe, "DROP TABLE data")

    def test_rejects_access_to_other_tables(self) -> None:
        with self.assertRaises((pd.errors.DatabaseError, sqlite3.Error)):
            execute_query(self.dataframe, "SELECT * FROM sqlite_master")


if __name__ == "__main__":
    unittest.main()

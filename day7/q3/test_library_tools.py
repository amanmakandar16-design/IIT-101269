import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import library_tools


class LibraryToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.library_file = Path(self.temp_dir.name) / "library.json"
        self.library_file.write_text(
            json.dumps(
                {
                    "books": [
                        {
                            "book_id": "B001",
                            "title": "The Hobbit",
                            "author": "J. R. R. Tolkien",
                            "total_copies": 1,
                        }
                    ],
                    "loans": [],
                }
            ),
            encoding="utf-8",
        )
        self.file_patch = patch.object(library_tools, "LIBRARY_FILE", self.library_file)
        self.file_patch.start()
        self.addCleanup(self.file_patch.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def test_search_is_case_insensitive_and_returns_book_ids(self) -> None:
        self.assertEqual(
            library_tools.search_books("hobbit"),
            {
                "query": "hobbit",
                "books": [
                    {
                        "book_id": "B001",
                        "title": "The Hobbit",
                        "author": "J. R. R. Tolkien",
                    }
                ],
            },
        )
        self.assertEqual(library_tools.search_books("unknown")["books"], [])

    def test_issue_and_return_update_availability(self) -> None:
        self.assertTrue(library_tools.check_availability("B001")["available"])
        self.assertEqual(
            library_tools.issue_book("B001", "S1001")["status"], "issued"
        )
        self.assertFalse(library_tools.check_availability("B001")["available"])

        with self.assertRaisesRegex(library_tools.LibraryError, "No copies"):
            library_tools.issue_book("B001", "S1002")

        self.assertEqual(
            library_tools.return_book("B001", "s1001")["status"], "returned"
        )
        self.assertTrue(library_tools.check_availability("B001")["available"])

    def test_dispatch_validates_arguments_and_reports_domain_errors(self) -> None:
        self.assertEqual(
            library_tools.execute_tool_call(
                "check_availability", '{"book_id": "missing"}'
            ),
            {"error": "No book found with ID 'missing'."},
        )
        with self.assertRaisesRegex(ValueError, "invalid arguments"):
            library_tools.execute_tool_call("issue_book", '{"book_id": "B001"}')
        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            library_tools.execute_tool_call("search_books", "{")


if __name__ == "__main__":
    unittest.main()

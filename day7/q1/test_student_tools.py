import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import student_tools


class StudentToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.students_file = Path(self.temp_dir.name) / "students.csv"
        with self.students_file.open("w", encoding="utf-8", newline="") as csv_file:
            writer = csv.DictWriter(
                csv_file,
                fieldnames=[
                    "roll_number",
                    "name",
                    "class",
                    "Math",
                    "Science",
                ],
            )
            writer.writeheader()
            writer.writerow(
                {
                    "roll_number": "S1",
                    "name": "Sam Student",
                    "class": "10-A",
                    "Math": "80",
                    "Science": "60",
                }
            )
            writer.writerow(
                {
                    "roll_number": "S2",
                    "name": "Alex Learner",
                    "class": "10-B",
                    "Math": "39",
                    "Science": "90",
                }
            )
        self.file_patch = patch.object(student_tools, "STUDENTS_FILE", self.students_file)
        self.file_patch.start()
        self.addCleanup(self.file_patch.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def test_student_tools_return_details_marks_percentage_and_result(self) -> None:
        self.assertEqual(
            student_tools.search_student(" s1 "),
            {"roll_number": "S1", "name": "Sam Student", "class": "10-A"},
        )
        self.assertEqual(
            student_tools.check_marks("S1"),
            {
                "roll_number": "S1",
                "marks": {"Math": 80, "Science": 60},
                "total_marks": 140,
                "maximum_marks": 200,
            },
        )
        self.assertEqual(
            student_tools.calculate_percentage("S1"),
            {"roll_number": "S1", "percentage": 70.0},
        )
        self.assertEqual(
            student_tools.check_result("S1")["result"],
            "Pass",
        )
        self.assertEqual(
            student_tools.check_result("S2")["failed_subjects"],
            ["Math"],
        )
        self.assertEqual(student_tools.check_result("S2")["result"], "Fail")

    def test_tool_dispatch_reports_missing_student_and_rejects_unknown_tool(self) -> None:
        result = student_tools.execute_tool_call(
            "search_student", '{"roll_number": "missing"}'
        )
        self.assertIn("error", result)
        with self.assertRaisesRegex(ValueError, "Unknown student tool"):
            student_tools.execute_tool_call("delete_student", "{}")

    def test_tool_dispatch_rejects_invalid_arguments(self) -> None:
        with self.assertRaisesRegex(ValueError, "requires only a string roll_number"):
            student_tools.execute_tool_call(
                "search_student", '{"roll_number": 123}'
            )


if __name__ == "__main__":
    unittest.main()

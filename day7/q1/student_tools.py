import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


STUDENTS_FILE = Path(__file__).resolve().parent / "students.csv"
PASS_MARKS = 40
STUDENT_COLUMNS = {"roll_number", "name", "class"}


class StudentNotFoundError(LookupError):
    pass


@dataclass(frozen=True)
class Student:
    roll_number: str
    name: str
    class_name: str
    marks: dict[str, int]


def _load_students() -> dict[str, Student]:
    students: dict[str, Student] = {}

    with STUDENTS_FILE.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames is None:
            raise ValueError("The student CSV file is empty.")

        missing_columns = STUDENT_COLUMNS - set(reader.fieldnames)
        if missing_columns:
            raise ValueError(
                f"The student CSV is missing columns: {', '.join(sorted(missing_columns))}."
            )

        subject_columns = [
            column for column in reader.fieldnames if column not in STUDENT_COLUMNS
        ]
        if not subject_columns:
            raise ValueError("The student CSV must contain at least one subject column.")

        for row_number, row in enumerate(reader, start=2):
            roll_number = (row.get("roll_number") or "").strip()
            name = (row.get("name") or "").strip()
            class_name = (row.get("class") or "").strip()
            if not roll_number or not name or not class_name:
                raise ValueError(
                    f"Student data on CSV row {row_number} has a blank required field."
                )

            normalized_roll_number = roll_number.casefold()
            if normalized_roll_number in students:
                raise ValueError(f"Duplicate roll number {roll_number!r} in student CSV.")

            marks: dict[str, int] = {}
            for subject in subject_columns:
                raw_mark = (row.get(subject) or "").strip()
                try:
                    mark = int(raw_mark)
                except ValueError as error:
                    raise ValueError(
                        f"Invalid mark for {subject!r} on CSV row {row_number}: "
                        f"{raw_mark!r}."
                    ) from error
                if not 0 <= mark <= 100:
                    raise ValueError(
                        f"Mark for {subject!r} on CSV row {row_number} "
                        "must be between 0 and 100."
                    )
                marks[subject] = mark

            students[normalized_roll_number] = Student(
                roll_number=roll_number,
                name=name,
                class_name=class_name,
                marks=marks,
            )

    return students


def _get_student(roll_number: str) -> Student:
    normalized_roll_number = roll_number.strip().casefold()
    if not normalized_roll_number:
        raise ValueError("Enter a roll number.")

    student = _load_students().get(normalized_roll_number)
    if student is None:
        raise StudentNotFoundError(f"No student found with roll number {roll_number!r}.")
    return student


def search_student(roll_number: str) -> dict[str, str]:
    student = _get_student(roll_number)
    return {
        "roll_number": student.roll_number,
        "name": student.name,
        "class": student.class_name,
    }


def check_marks(roll_number: str) -> dict[str, Any]:
    student = _get_student(roll_number)
    return {
        "roll_number": student.roll_number,
        "marks": student.marks,
        "total_marks": sum(student.marks.values()),
        "maximum_marks": len(student.marks) * 100,
    }


def calculate_percentage(roll_number: str) -> dict[str, Any]:
    student = _get_student(roll_number)
    total_marks = sum(student.marks.values())
    maximum_marks = len(student.marks) * 100
    return {
        "roll_number": student.roll_number,
        "percentage": round(total_marks / maximum_marks * 100, 2),
    }


def check_result(roll_number: str) -> dict[str, Any]:
    student = _get_student(roll_number)
    failed_subjects = [
        subject for subject, mark in student.marks.items() if mark < PASS_MARKS
    ]
    return {
        "roll_number": student.roll_number,
        "result": "Fail" if failed_subjects else "Pass",
        "pass_marks_per_subject": PASS_MARKS,
        "failed_subjects": failed_subjects,
    }


STUDENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_student",
            "description": "Find a student's name and class using their roll number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "roll_number": {
                        "type": "string",
                        "description": "The student's exact roll number.",
                    }
                },
                "required": ["roll_number"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_marks",
            "description": "Get a student's marks in every subject and their total.",
            "parameters": {
                "type": "object",
                "properties": {
                    "roll_number": {
                        "type": "string",
                        "description": "The student's exact roll number.",
                    }
                },
                "required": ["roll_number"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_percentage",
            "description": "Calculate a student's percentage from their subject marks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "roll_number": {
                        "type": "string",
                        "description": "The student's exact roll number.",
                    }
                },
                "required": ["roll_number"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_result",
            "description": (
                "Check whether a student passed. Every subject requires at least "
                f"{PASS_MARKS} out of 100."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "roll_number": {
                        "type": "string",
                        "description": "The student's exact roll number.",
                    }
                },
                "required": ["roll_number"],
                "additionalProperties": False,
            },
        },
    },
]

_TOOL_FUNCTIONS = {
    "search_student": search_student,
    "check_marks": check_marks,
    "calculate_percentage": calculate_percentage,
    "check_result": check_result,
}


def execute_tool_call(name: str, arguments_json: str) -> dict[str, Any]:
    function = _TOOL_FUNCTIONS.get(name)
    if function is None:
        raise ValueError(f"Unknown student tool: {name}.")

    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError as error:
        raise ValueError(f"The {name} tool received invalid JSON arguments.") from error

    if (
        not isinstance(arguments, dict)
        or set(arguments) != {"roll_number"}
        or not isinstance(arguments["roll_number"], str)
    ):
        raise ValueError(f"The {name} tool requires only a string roll_number.")

    try:
        return function(arguments["roll_number"])
    except StudentNotFoundError as error:
        return {"error": str(error)}

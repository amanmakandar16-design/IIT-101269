import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


LIBRARY_FILE = Path(__file__).resolve().parent / "library.json"


class LibraryError(LookupError):
    pass


def _load_library() -> dict[str, Any]:
    with LIBRARY_FILE.open("r", encoding="utf-8") as data_file:
        data = json.load(data_file)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("books"), list)
        or not isinstance(data.get("loans"), list)
    ):
        raise ValueError("The library file must contain books and loans lists.")

    book_ids: set[str] = set()
    for book in data["books"]:
        if not isinstance(book, dict):
            raise ValueError("The library file contains an invalid book record.")
        book_id = book.get("book_id")
        title = book.get("title")
        author = book.get("author")
        total_copies = book.get("total_copies")
        if (
            not isinstance(book_id, str)
            or not book_id.strip()
            or not isinstance(title, str)
            or not title.strip()
            or not isinstance(author, str)
            or not author.strip()
            or isinstance(total_copies, bool)
            or not isinstance(total_copies, int)
            or total_copies < 1
        ):
            raise ValueError("The library file contains an invalid book record.")
        if book_id in book_ids:
            raise ValueError(f"Duplicate book ID {book_id!r} in the library file.")
        book_ids.add(book_id)

    active_loans: set[tuple[str, str]] = set()
    loan_counts: dict[str, int] = {}
    for loan in data["loans"]:
        if not isinstance(loan, dict):
            raise ValueError("The library file contains an invalid loan record.")
        book_id = loan.get("book_id")
        student_id = loan.get("student_id")
        issued_at = loan.get("issued_at")
        if (
            not isinstance(book_id, str)
            or book_id not in book_ids
            or not isinstance(student_id, str)
            or not student_id.strip()
            or not isinstance(issued_at, str)
            or not issued_at.strip()
        ):
            raise ValueError("The library file contains an invalid loan record.")
        loan_key = (book_id, student_id.casefold())
        if loan_key in active_loans:
            raise ValueError("The library file contains a duplicate active loan.")
        active_loans.add(loan_key)
        loan_counts[book_id] = loan_counts.get(book_id, 0) + 1

    for book in data["books"]:
        if loan_counts.get(book["book_id"], 0) > book["total_copies"]:
            raise ValueError(
                f"Book {book['book_id']!r} has more active loans than copies."
            )
    return data


def _save_library(data: dict[str, Any]) -> None:
    temporary_file = LIBRARY_FILE.with_suffix(".json.tmp")
    with temporary_file.open("w", encoding="utf-8") as data_file:
        json.dump(data, data_file, indent=2)
        data_file.write("\n")
    temporary_file.replace(LIBRARY_FILE)


def _validate_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Enter a {label}.")
    return value.strip()


def _get_book(data: dict[str, Any], book_id: str) -> dict[str, Any]:
    normalized_id = _validate_text(book_id, "book ID")
    for book in data["books"]:
        if book["book_id"].casefold() == normalized_id.casefold():
            return book
    raise LibraryError(f"No book found with ID {normalized_id!r}.")


def _available_copies(data: dict[str, Any], book_id: str) -> int:
    active_loans = sum(loan["book_id"] == book_id for loan in data["loans"])
    book = next(item for item in data["books"] if item["book_id"] == book_id)
    return book["total_copies"] - active_loans


def search_books(title: str) -> dict[str, Any]:
    query = _validate_text(title, "book title")
    data = _load_library()
    matches = [
        {
            "book_id": book["book_id"],
            "title": book["title"],
            "author": book["author"],
        }
        for book in data["books"]
        if query.casefold() in book["title"].casefold()
    ]
    return {"query": query, "books": matches}


def check_availability(book_id: str) -> dict[str, Any]:
    data = _load_library()
    book = _get_book(data, book_id)
    available = _available_copies(data, book["book_id"])
    return {
        "book_id": book["book_id"],
        "title": book["title"],
        "available": available > 0,
        "available_copies": available,
        "total_copies": book["total_copies"],
    }


def issue_book(book_id: str, student_id: str) -> dict[str, str]:
    normalized_student_id = _validate_text(student_id, "student ID")
    data = _load_library()
    book = _get_book(data, book_id)
    if any(
        loan["book_id"] == book["book_id"]
        and loan["student_id"].casefold() == normalized_student_id.casefold()
        for loan in data["loans"]
    ):
        raise LibraryError(
            f"Student {normalized_student_id!r} already has this book issued."
        )
    available = _available_copies(data, book["book_id"])
    if available == 0:
        raise LibraryError(f"No copies of {book['title']!r} are currently available.")

    data["loans"].append(
        {
            "book_id": book["book_id"],
            "student_id": normalized_student_id,
            "issued_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )
    _save_library(data)
    return {
        "book_id": book["book_id"],
        "title": book["title"],
        "student_id": normalized_student_id,
        "status": "issued",
    }


def return_book(book_id: str, student_id: str) -> dict[str, str]:
    normalized_student_id = _validate_text(student_id, "student ID")
    data = _load_library()
    book = _get_book(data, book_id)
    for index, loan in enumerate(data["loans"]):
        if (
            loan["book_id"] == book["book_id"]
            and loan["student_id"].casefold() == normalized_student_id.casefold()
        ):
            del data["loans"][index]
            _save_library(data)
            return {
                "book_id": book["book_id"],
                "title": book["title"],
                "student_id": normalized_student_id,
                "status": "returned",
            }
    raise LibraryError(
        f"Student {normalized_student_id!r} has no active loan for {book['title']!r}."
    )


_BOOK_ID = {
    "type": "string",
    "description": "The exact book ID returned by search_books.",
}
_STUDENT_ID = {
    "type": "string",
    "description": "The student's exact ID, provided explicitly by the user.",
}

LIBRARY_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_books",
            "description": "Search the library catalog by all or part of a book title.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "The book title or part of the title.",
                    }
                },
                "required": ["title"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check available copies for a book ID.",
            "parameters": {
                "type": "object",
                "properties": {"book_id": _BOOK_ID},
                "required": ["book_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "issue_book",
            "description": "Issue an available book to a student ID.",
            "parameters": {
                "type": "object",
                "properties": {"book_id": _BOOK_ID, "student_id": _STUDENT_ID},
                "required": ["book_id", "student_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "return_book",
            "description": "Return a book currently issued to a student ID.",
            "parameters": {
                "type": "object",
                "properties": {"book_id": _BOOK_ID, "student_id": _STUDENT_ID},
                "required": ["book_id", "student_id"],
                "additionalProperties": False,
            },
        },
    },
]

_TOOL_FUNCTIONS: dict[str, Callable[..., dict[str, Any]]] = {
    "search_books": search_books,
    "check_availability": check_availability,
    "issue_book": issue_book,
    "return_book": return_book,
}
_REQUIRED_ARGUMENTS = {
    "search_books": {"title"},
    "check_availability": {"book_id"},
    "issue_book": {"book_id", "student_id"},
    "return_book": {"book_id", "student_id"},
}


def execute_tool_call(name: str, arguments_json: str) -> dict[str, Any]:
    function = _TOOL_FUNCTIONS.get(name)
    if function is None:
        raise ValueError(f"Unknown library tool: {name}.")

    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError as error:
        raise ValueError(f"The {name} tool received invalid JSON arguments.") from error

    if (
        not isinstance(arguments, dict)
        or set(arguments) != _REQUIRED_ARGUMENTS[name]
        or any(not isinstance(value, str) for value in arguments.values())
    ):
        raise ValueError(f"The {name} tool received invalid arguments.")

    try:
        return function(**arguments)
    except LibraryError as error:
        return {"error": str(error)}

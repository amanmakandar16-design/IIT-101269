import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable


ACCOUNTS_FILE = Path(__file__).resolve().parent / "accounts.json"
CENT = Decimal("0.01")
MAX_HISTORY_LIMIT = 20


class AccountNotFoundError(LookupError):
    pass


def _load_accounts() -> dict[str, Any]:
    with ACCOUNTS_FILE.open("r", encoding="utf-8") as data_file:
        data = json.load(data_file)
    if not isinstance(data, dict) or not isinstance(data.get("accounts"), dict):
        raise ValueError("The accounts file must contain an accounts object.")

    for account_id, account in data["accounts"].items():
        if (
            not isinstance(account, dict)
            or "balance" not in account
            or not isinstance(account.get("transactions"), list)
        ):
            raise ValueError(f"Account {account_id!r} has invalid stored data.")
        _parse_amount(account["balance"], "stored balance", allow_zero=True)
    return data


def _save_accounts(data: dict[str, Any]) -> None:
    temporary_file = ACCOUNTS_FILE.with_suffix(".json.tmp")
    with temporary_file.open("w", encoding="utf-8") as data_file:
        json.dump(data, data_file, indent=2)
        data_file.write("\n")
    temporary_file.replace(ACCOUNTS_FILE)


def _parse_amount(value: Any, label: str, allow_zero: bool = False) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{label.capitalize()} must be a positive amount.")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValueError(f"{label.capitalize()} must be a valid amount.") from error

    if not amount.is_finite():
        raise ValueError(f"{label.capitalize()} must be a finite amount.")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValueError(f"{label.capitalize()} must be greater than zero.")
    if amount.quantize(CENT) != amount:
        raise ValueError(f"{label.capitalize()} cannot have fractions of a cent.")
    return amount


def _get_account(data: dict[str, Any], account_id: str) -> dict[str, Any]:
    normalized_id = account_id.strip()
    if not normalized_id:
        raise ValueError("Enter an account ID.")
    account = data["accounts"].get(normalized_id)
    if account is None:
        raise AccountNotFoundError(f"No demo account found with ID {normalized_id!r}.")
    return account


def check_balance(account_id: str) -> dict[str, str]:
    data = _load_accounts()
    account = _get_account(data, account_id)
    balance = _parse_amount(account["balance"], "stored balance", allow_zero=True)
    return {"account_id": account_id.strip(), "balance": f"{balance:.2f}"}


def _record_transaction(
    account_id: str, amount: Any, transaction_type: str
) -> dict[str, str]:
    data = _load_accounts()
    account = _get_account(data, account_id)
    transaction_amount = _parse_amount(amount, "Amount")
    balance = _parse_amount(account["balance"], "stored balance", allow_zero=True)

    if transaction_type == "withdrawal" and transaction_amount > balance:
        raise ValueError("Insufficient funds for this withdrawal.")

    new_balance = (
        balance + transaction_amount
        if transaction_type == "deposit"
        else balance - transaction_amount
    )
    transaction = {
        "type": transaction_type,
        "amount": f"{transaction_amount:.2f}",
        "balance_after": f"{new_balance:.2f}",
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    account["balance"] = f"{new_balance:.2f}"
    account["transactions"].append(transaction)
    _save_accounts(data)
    return {
        "account_id": account_id.strip(),
        "transaction": transaction_type,
        "amount": transaction["amount"],
        "balance": transaction["balance_after"],
    }


def deposit_money(account_id: str, amount: Any) -> dict[str, str]:
    return _record_transaction(account_id, amount, "deposit")


def withdraw_money(account_id: str, amount: Any) -> dict[str, str]:
    return _record_transaction(account_id, amount, "withdrawal")


def transaction_history(account_id: str, limit: int = 5) -> dict[str, Any]:
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("History limit must be a whole number.")
    if not 1 <= limit <= MAX_HISTORY_LIMIT:
        raise ValueError(f"History limit must be between 1 and {MAX_HISTORY_LIMIT}.")

    data = _load_accounts()
    account = _get_account(data, account_id)
    return {
        "account_id": account_id.strip(),
        "transactions": list(reversed(account["transactions"][-limit:])),
    }


_ACCOUNT_ID = {
    "type": "string",
    "description": "The exact ID of a demo account, such as 1001 or 2002.",
}
_AMOUNT = {
    "type": "number",
    "description": "A positive amount in the demo account's currency.",
}

BANK_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_balance",
            "description": "Check the current balance of a demo account.",
            "parameters": {
                "type": "object",
                "properties": {"account_id": _ACCOUNT_ID},
                "required": ["account_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "deposit_money",
            "description": "Deposit a positive amount into a demo account.",
            "parameters": {
                "type": "object",
                "properties": {"account_id": _ACCOUNT_ID, "amount": _AMOUNT},
                "required": ["account_id", "amount"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "withdraw_money",
            "description": "Withdraw a positive amount from a demo account.",
            "parameters": {
                "type": "object",
                "properties": {"account_id": _ACCOUNT_ID, "amount": _AMOUNT},
                "required": ["account_id", "amount"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transaction_history",
            "description": (
                "Show the most recent transactions for a demo account, newest first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "account_id": _ACCOUNT_ID,
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent transactions, from 1 to 20.",
                    },
                },
                "required": ["account_id"],
                "additionalProperties": False,
            },
        },
    },
]

_TOOL_FUNCTIONS: dict[str, Callable[..., dict[str, Any]]] = {
    "check_balance": check_balance,
    "deposit_money": deposit_money,
    "withdraw_money": withdraw_money,
    "transaction_history": transaction_history,
}

_REQUIRED_ARGUMENTS = {
    "check_balance": {"account_id"},
    "deposit_money": {"account_id", "amount"},
    "withdraw_money": {"account_id", "amount"},
    "transaction_history": {"account_id"},
}


def execute_tool_call(name: str, arguments_json: str) -> dict[str, Any]:
    function = _TOOL_FUNCTIONS.get(name)
    if function is None:
        raise ValueError(f"Unknown banking tool: {name}.")

    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError as error:
        raise ValueError(f"The {name} tool received invalid JSON arguments.") from error

    allowed_arguments = _REQUIRED_ARGUMENTS[name]
    if (
        not isinstance(arguments, dict)
        or not allowed_arguments.issubset(arguments)
        or set(arguments) - allowed_arguments - {"limit"}
        or (name != "transaction_history" and set(arguments) != allowed_arguments)
    ):
        raise ValueError(f"The {name} tool received invalid arguments.")
    if not isinstance(arguments.get("account_id"), str):
        raise ValueError(f"The {name} tool requires a string account_id.")

    try:
        return function(**arguments)
    except AccountNotFoundError as error:
        return {"error": str(error)}

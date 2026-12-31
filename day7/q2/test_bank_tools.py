import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bank_tools


class BankingToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.accounts_file = Path(self.temp_dir.name) / "accounts.json"
        self.accounts_file.write_text(
            json.dumps(
                {
                    "accounts": {
                        "1001": {
                            "type": "checking",
                            "balance": "100.00",
                            "transactions": [],
                        }
                    }
                }
            ),
            encoding="utf-8",
        )
        self.file_patch = patch.object(
            bank_tools, "ACCOUNTS_FILE", self.accounts_file
        )
        self.file_patch.start()
        self.addCleanup(self.file_patch.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def test_deposit_withdrawal_and_balance_update(self) -> None:
        self.assertEqual(
            bank_tools.deposit_money("1001", "25.50"),
            {
                "account_id": "1001",
                "transaction": "deposit",
                "amount": "25.50",
                "balance": "125.50",
            },
        )
        self.assertEqual(
            bank_tools.withdraw_money("1001", 25),
            {
                "account_id": "1001",
                "transaction": "withdrawal",
                "amount": "25.00",
                "balance": "100.50",
            },
        )
        self.assertEqual(
            bank_tools.check_balance("1001"),
            {"account_id": "1001", "balance": "100.50"},
        )

    def test_rejects_invalid_amounts_and_prevents_overdraft(self) -> None:
        for amount in ("0", "-1", "1.001", "NaN"):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    bank_tools.deposit_money("1001", amount)

        with self.assertRaisesRegex(ValueError, "Insufficient funds"):
            bank_tools.withdraw_money("1001", "100.01")
        self.assertEqual(bank_tools.check_balance("1001")["balance"], "100.00")

    def test_history_is_newest_first_and_dispatch_handles_errors(self) -> None:
        bank_tools.deposit_money("1001", "10")
        bank_tools.withdraw_money("1001", "4")
        history = bank_tools.transaction_history("1001")
        self.assertEqual(
            [transaction["type"] for transaction in history["transactions"]],
            ["withdrawal", "deposit"],
        )
        self.assertEqual(
            bank_tools.execute_tool_call(
                "check_balance", '{"account_id": "missing"}'
            ),
            {"error": "No demo account found with ID 'missing'."},
        )
        with self.assertRaisesRegex(ValueError, "invalid arguments"):
            bank_tools.execute_tool_call(
                "deposit_money", '{"account_id": "1001"}'
            )

    def test_rejects_invalid_history_limits(self) -> None:
        for limit in (0, 21, True):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    bank_tools.transaction_history("1001", limit)


if __name__ == "__main__":
    unittest.main()

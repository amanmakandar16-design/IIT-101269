import sqlite3

import pandas as pd


def _read_only_authorizer(
    action: int,
    argument_1: str | None,
    argument_2: str | None,
    database_name: str | None,
    trigger_name: str | None,
) -> int:
    del argument_2, database_name, trigger_name

    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and argument_1 == "data":
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute_query(dataframe: pd.DataFrame, query: str) -> pd.DataFrame:
    """Run a read-only SQL query against a dataframe exposed as table `data`."""
    with sqlite3.connect(":memory:") as connection:
        dataframe.to_sql("data", connection, index=False, if_exists="replace")
        connection.set_authorizer(_read_only_authorizer)
        return pd.read_sql_query(query, connection)

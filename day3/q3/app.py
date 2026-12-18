import hashlib
import hmac
import secrets
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st


DATA_DIR = Path(__file__).resolve().parent
USERS_FILE = DATA_DIR / "users.csv"
USERFILES_FILE = DATA_DIR / "userfiles.csv"
USER_COLUMNS = ["userid", "username", "password_salt", "password_hash"]
USERFILE_COLUMNS = ["userid", "csv_file_name", "uploaded_at"]
PASSWORD_HASH_ITERATIONS = 200_000


def _read_table(path: Path, columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        empty_table = pd.DataFrame(columns=columns)
        empty_table.to_csv(path, index=False)
        return empty_table

    table = pd.read_csv(path)
    missing_columns = set(columns) - set(table.columns)
    if missing_columns:
        raise ValueError(
            f"{path.name} is missing required columns: {', '.join(sorted(missing_columns))}"
        )
    return table[columns]


def _hash_password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    ).hex()


def register_user(username: str, password: str) -> str:
    username = username.strip()
    if not username or not password:
        raise ValueError("Enter both a username and password.")

    users = _read_table(USERS_FILE, USER_COLUMNS)
    matching_usernames = users["username"].astype(str).str.casefold()
    if matching_usernames.eq(username.casefold()).any():
        raise ValueError("That username is already registered.")

    salt = secrets.token_bytes(16)
    userid = str(uuid.uuid4())
    new_user = pd.DataFrame(
        [
            {
                "userid": userid,
                "username": username,
                "password_salt": salt.hex(),
                "password_hash": _hash_password(password, salt),
            }
        ]
    )
    pd.concat([users, new_user], ignore_index=True).to_csv(USERS_FILE, index=False)
    return userid


def authenticate_user(username: str, password: str) -> dict[str, str] | None:
    users = _read_table(USERS_FILE, USER_COLUMNS)
    matching_users = users[
        users["username"].astype(str).str.casefold().eq(username.strip().casefold())
    ]
    if matching_users.empty:
        return None

    user = matching_users.iloc[0]
    salt = bytes.fromhex(str(user["password_salt"]))
    expected_hash = str(user["password_hash"])
    if not hmac.compare_digest(_hash_password(password, salt), expected_hash):
        return None
    return {"userid": str(user["userid"]), "username": str(user["username"])}


def record_upload(userid: str, filename: str) -> None:
    history = _read_table(USERFILES_FILE, USERFILE_COLUMNS)
    new_record = pd.DataFrame(
        [
            {
                "userid": userid,
                "csv_file_name": filename,
                "uploaded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
        ]
    )
    pd.concat([history, new_record], ignore_index=True).to_csv(
        USERFILES_FILE, index=False
    )


def _show_home() -> None:
    st.title("CSV Explorer")
    st.write("Explore CSV files and keep a personal history of your uploads.")


def _show_login() -> None:
    st.title("Login")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login", type="primary")

    if submitted:
        try:
            user = authenticate_user(username, password)
        except (OSError, ValueError, pd.errors.ParserError) as error:
            st.error(f"Could not read the user data: {error}")
            return
        if user is None:
            st.error("Invalid username or password.")
            return
        st.session_state.userid = user["userid"]
        st.session_state.username = user["username"]
        st.rerun()


def _show_register() -> None:
    st.title("Register")
    with st.form("register_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Create account", type="primary")

    if submitted:
        if password != confirm_password:
            st.error("The passwords do not match.")
            return
        try:
            userid = register_user(username, password)
        except (OSError, ValueError, pd.errors.ParserError) as error:
            st.error(f"Could not create the account: {error}")
            return
        st.session_state.userid = userid
        st.session_state.username = username.strip()
        st.rerun()


def _show_csv_explorer() -> None:
    st.title("Explore CSV")
    uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])
    if not st.button("Explore CSV", type="primary"):
        return
    if uploaded_file is None:
        st.error("Choose a CSV file first.")
        return

    try:
        data = pd.read_csv(uploaded_file)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as error:
        st.error(f"Could not read this CSV file: {error}")
        return

    st.dataframe(data, use_container_width=True)
    try:
        record_upload(st.session_state.userid, uploaded_file.name)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"The CSV was read, but its upload history could not be saved: {error}")
    else:
        st.success("CSV upload added to your history.")


def _show_history() -> None:
    st.title("See history")
    try:
        history = _read_table(USERFILES_FILE, USERFILE_COLUMNS)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"Could not read upload history: {error}")
        return

    user_history = history[history["userid"].astype(str) == st.session_state.userid]
    if user_history.empty:
        st.info("You have not explored any CSV files yet.")
        return
    st.dataframe(
        user_history[["csv_file_name", "uploaded_at"]].rename(
            columns={"csv_file_name": "CSV file name", "uploaded_at": "Date-time of upload"}
        ),
        use_container_width=True,
        hide_index=True,
    )


def main() -> None:
    st.set_page_config(page_title="CSV Explorer", page_icon="📄")
    st.sidebar.title("CSV Explorer")
    authenticated = bool(st.session_state.get("userid"))

    if authenticated:
        menu = st.sidebar.radio(
            "Menu", ["Explore CSV", "See history", "Logout"]
        )
    else:
        menu = st.sidebar.radio("Menu", ["Home", "Login", "Register"])

    if menu == "Home":
        _show_home()
    elif menu == "Login":
        _show_login()
    elif menu == "Register":
        _show_register()
    elif menu == "Explore CSV":
        st.caption(f"Signed in as {st.session_state.username}")
        _show_csv_explorer()
    elif menu == "See history":
        _show_history()
    else:
        st.session_state.pop("userid", None)
        st.session_state.pop("username", None)
        st.rerun()


if __name__ == "__main__":
    main()

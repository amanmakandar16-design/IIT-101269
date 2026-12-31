# Banking Assistant Agent

A Streamlit and Groq tool-calling assistant for checking balances, depositing
and withdrawing demo money, and viewing recent transactions.

> This is a local demonstration, not a real banking service. It has no user
> authentication and must not be used with real account information or funds.

## Install

Run these commands from this folder:

```powershell
python -m pip install -r requirements.txt
```

## Configure Groq

Create a `.env` file beside `app.py` and set your Groq API key:

```text
GROQ_API_KEY=your_groq_api_key
```

Do not commit `.env` or share your API key. If a key has been shared publicly,
revoke it and create a replacement.

## Run

```powershell
python -m streamlit run app.py
```

The included demo accounts are checking account `1001` and savings account
`2002`. Balances and transaction history are stored in `accounts.json`.
Transactions accept positive amounts up to two decimal places; withdrawals
cannot exceed the current demo balance.

Example requests:

- “Check the balance of account 1001.”
- “Deposit 25.50 into account 1001.”
- “Withdraw 10 from account 2002.”
- “Show the last 5 transactions for account 1001.”

## Test

```powershell
python -m unittest -v
```

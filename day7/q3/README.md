# Library Assistant Agent

A Streamlit chat assistant that uses Groq tool calling to search a demo book
catalog, check availability, issue books to students, and record returns.

## Install

Run these commands from this folder:

```powershell
python -m pip install -r requirements.txt
```

## Configure Groq

Create a `.env` file beside `app.py` and add your Groq API key:

```text
GROQ_API_KEY=your_groq_api_key
```

Do not commit `.env` or share your API key. If a key has been shared, revoke it
and create a replacement.

## Run

```powershell
python -m streamlit run app.py
```

The demo catalog is in `library.json`. Book IDs are used for availability
checks and loan actions; provide the exact student ID to issue or return a
book. Active loans and available copy counts are saved in the same file.
This demo does not authenticate student identities.

## Test

```powershell
python -m unittest -v
```

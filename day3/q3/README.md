# CSV Explorer

A Streamlit app with registration, login, CSV exploration, and per-user upload
history. Account records are stored in `users.csv` with salted password hashes.
Upload history is stored in `userfiles.csv`.

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Both data files are created beside `app.py` when first needed. The upload
history records `userid`, `csv_file_name`, and `uploaded_at` (local time with
its UTC offset).

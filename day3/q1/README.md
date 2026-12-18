# CSV SQL Explorer

Upload a CSV file, enter a read-only SQL query, and view the result in the page.
The uploaded dataframe is available to SQL as the table `data`.

```sql
SELECT * FROM data LIMIT 100;
```

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Queries can only read the uploaded `data` table; database changes and access to
other tables are denied.

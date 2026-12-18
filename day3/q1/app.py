import sqlite3

import pandas as pd
import streamlit as st

from sql_runner import execute_query


st.set_page_config(page_title="CSV SQL Explorer", page_icon="📊", layout="wide")
st.title("CSV SQL Explorer")
st.write("Upload a CSV, then query its contents with SQL.")

uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])

if uploaded_file is None:
    st.info("Upload a CSV file to get started.")
    st.stop()

try:
    dataframe = pd.read_csv(uploaded_file)
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, OSError) as error:
    st.error(f"Could not read the CSV file: {error}")
    st.stop()

st.subheader("CSV preview")
st.caption(f"{len(dataframe):,} rows · {len(dataframe.columns):,} columns")
st.dataframe(dataframe.head(20), width="stretch")

st.subheader("SQL query")
st.caption("Query the uploaded dataframe using the table name `data`.")
query = st.text_area(
    "Enter a read-only SQL query",
    value="SELECT * FROM data LIMIT 100;",
    height=160,
)

if st.button("Run query", type="primary"):
    try:
        result = execute_query(dataframe, query)
    except (pd.errors.DatabaseError, sqlite3.Error, ValueError) as error:
        st.error(f"Query failed: {error}")
    else:
        st.subheader("Query result")
        st.caption(f"{len(result):,} rows · {len(result.columns):,} columns")
        st.dataframe(result, width="stretch")

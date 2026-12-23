import os
import re
import streamlit as st
import pandas as pd
from pandasql import sqldf
from dotenv import load_dotenv
from groq import Groq
from sqlalchemy.engine import Connection

# Compatibility fix for pandasql with SQLAlchemy 2.0+ and Pandas 2.x
if not hasattr(Connection, "cursor"):
    Connection.cursor = lambda self: self.connection.cursor()
if not hasattr(Connection, "commit"):
    Connection.commit = lambda self: self.connection.commit()
if not hasattr(Connection, "rollback"):
    Connection.rollback = lambda self: self.connection.rollback()

# Load environment variables from .env
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Page configuration
st.set_page_config(page_title="CSV Text-to-SQL Assistant", page_icon="📊", layout="centered")
st.title("📊 CSV Natural Language to SQL")
st.caption("Upload a CSV, view its schema, ask questions in plain English, and get SQL + simple explanations.")

# --- Sidebar Configuration ---
with st.sidebar:
    st.header("⚙️ Settings")
    if GROQ_API_KEY:
        st.success("✅ `GROQ_API_KEY` loaded from `.env`")
    else:
        st.error("❌ `GROQ_API_KEY` not found in `.env`")

    model_name = st.selectbox(
        "Select Groq Model",
        options=[
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "qwen/qwen3.8-27b",
        ],
    )

# --- Helper Functions ---
def get_groq_client() -> Groq:
    if not GROQ_API_KEY:
        st.error("Missing `GROQ_API_KEY`. Add it to your `.env` file and rerun.")
        st.stop()
    return Groq(api_key=GROQ_API_KEY)


def build_schema_prompt(df: pd.DataFrame) -> str:
    """Formats table name, column names, types, and sample values for the LLM."""
    lines = ["Table Name: df", "Columns:"]
    for col, dtype in df.dtypes.items():
        non_null = df[col].dropna()
        sample = non_null.iloc[0] if not non_null.empty else "NULL"
        lines.append(f'  - "{col}" ({dtype}) — sample value: {sample}')
    return "\n".join(lines)


def clean_sql(raw_output: str) -> str:
    """Removes markdown SQL code fences if returned by the LLM."""
    cleaned = re.sub(r"^```(?:sql)?\s*", "", raw_output.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def generate_sql(question: str, schema_info: str, model: str) -> str:
    """Uses Groq LLM to translate a natural language question into a SQLite query."""
    client = get_groq_client()
    system_prompt = (
        "You are an expert SQLite analyst. Convert the user's question into a valid SQLite SELECT query.\n"
        "Rules:\n"
        "1. Always query from the table named `df`.\n"
        "2. Wrap every column name in double quotes (e.g., \"col_name\").\n"
        "3. Return ONLY the SQL query with no markdown formatting, comments, or explanations."
    )
    user_prompt = f"Schema:\n{schema_info}\n\nQuestion: {question}"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
    )
    return clean_sql(response.choices[0].message.content)


def explain_results(question: str, sql_query: str, result_df: pd.DataFrame, model: str) -> str:
    """Uses Groq LLM to explain the SQL output in plain, everyday English."""
    client = get_groq_client()
    rows_preview = (
        result_df.head(30).to_string(index=False)
        if not result_df.empty
        else "No matching rows were returned."
    )

    system_prompt = (
        "You are a helpful data assistant. Explain the SQL query results in clear, "
        "simple English so anyone can understand the answer to their question."
    )
    user_prompt = (
        f"Original Question: {question}\n"
        f"SQL Executed: {sql_query}\n"
        f"Returned Data ({len(result_df)} rows):\n{rows_preview}"
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.5,
    )
    return response.choices[0].message.content


# --- Main Application Flow ---
uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)

    # 1. Display CSV Schema
    st.subheader("1. CSV Schema")
    schema_table = pd.DataFrame(
        {
            "Column Name": df.columns,
            "Data Type": df.dtypes.astype(str).values,
            "Non-Null Count": df.notnull().sum().values,
            "Sample Value": [
                df[col].dropna().iloc[0] if not df[col].dropna().empty else None
                for col in df.columns
            ],
        }
    )
    st.dataframe(schema_table, use_container_width=True, hide_index=True)

    with st.expander("Preview Data (First 5 Rows)"):
        st.dataframe(df.head(), use_container_width=True)

    st.divider()

    # 2. Natural Language Question -> SQL -> pandasql -> Explanation
    st.subheader("2. Ask a Question About Your Data")
    user_question = st.text_input(
        "Enter your question in plain English:",
        placeholder="e.g., Show all employees who work as a MANAGER.",
    )

    if st.button("Run Query", type="primary") and user_question:
        schema_prompt = build_schema_prompt(df)

        with st.spinner("Converting question to SQL..."):
            try:
                sql_query = generate_sql(user_question, schema_prompt, model_name)
                st.markdown("**Generated SQL Query:**")
                st.code(sql_query, language="sql")
            except Exception as e:
                st.error(f"Error generating SQL: {e}")
                st.stop()

        with st.spinner("Executing SQL on CSV using pandasql..."):
            try:
                result_df = sqldf(sql_query, {"df": df})
                st.markdown("**Query Results:**")
                st.dataframe(result_df, use_container_width=True)
            except Exception as e:
                st.error(f"SQL Execution Error: {e}")
                st.stop()

        with st.spinner("Generating simple English explanation..."):
            try:
                explanation = explain_results(user_question, sql_query, result_df, model_name)
                st.markdown("**Simple English Explanation:**")
                st.info(explanation)
            except Exception as e:
                st.error(f"Error explaining results: {e}")
else:
    st.info("Upload a CSV file above to inspect its schema and start querying.")
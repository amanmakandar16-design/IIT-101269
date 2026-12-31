from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import chromadb
import streamlit as st
from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings

ROOT = Path(__file__).resolve().parent
DEFAULT_DB_PATH = ROOT / "knowledge_base"
COLLECTION_NAME = "resumes"
DEFAULT_CHAT_MODEL = "google_genai:gemini-3.5-flash-lite"
DEFAULT_EMBEDDING_MODEL = "google_genai:gemini-embedding-2"


def configured_api_key() -> str:
    try:
        secret_value = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        secret_value = ""
    return str(secret_value or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()


def query_collection(database_path: str, question: str, api_key: str, embedding_model: str, result_count: int) -> list[dict[str, Any]]:
    db_path = Path(database_path).expanduser().resolve()
    if not db_path.is_dir():
        raise FileNotFoundError(f"Chroma database folder was not found: {db_path}")

    client = chromadb.PersistentClient(path=str(db_path))
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception as exc:
        raise ValueError(f"Could not open the '{COLLECTION_NAME}' collection in {db_path}.") from exc

    total = collection.count()
    if total == 0:
        return []

    embedder = init_embeddings(model=embedding_model, api_key=api_key)
    query_vector = embedder.embed_query(question)
    response = collection.query(
        query_embeddings=[query_vector],
        n_results=min(result_count, total),
        include=["documents", "metadatas", "distances"],
    )

    docs = (response.get("documents") or [[]])[0]
    metadata_rows = (response.get("metadatas") or [[]])[0]
    distance_rows = (response.get("distances") or [[]])[0]
    ids = (response.get("ids") or [[]])[0]
    matches = []
    for index, document in enumerate(docs):
        matches.append({
            "id": ids[index] if index < len(ids) else f"result-{index + 1}",
            "document": document or "",
            "metadata": metadata_rows[index] if index < len(metadata_rows) and metadata_rows[index] else {},
            "distance": distance_rows[index] if index < len(distance_rows) else None,
        })
    return matches


def summarize_matches(question: str, matches: list[dict[str, Any]], api_key: str, chat_model: str) -> Any:
    llm = init_chat_model(model=chat_model, api_key=api_key, temperature=0)
    candidate_context = "\n\n".join(
        f"Resume {index}: source={match['metadata'].get('source', match['id'])}\n{match['document']}"
        for index, match in enumerate(matches, start=1)
    )
    prompt = f"""You are assisting a human recruiter with a job-related resume review.
Compare the provided resume excerpts with the job description and report only evidence found in the excerpts.
For each resume, summarize relevant skills and experience, cite the resume source, and note information that is missing or unclear.
Do not infer protected traits, make unsupported claims, or present this as a hiring decision. Do not rank candidates or choose a best candidate. Keep the review concise and make clear that a human must verify the original resumes.

Job description:
{question}

Retrieved resume excerpts:
{candidate_context}
"""
    return llm.invoke(prompt)


st.set_page_config(page_title="Resume Match Assistant", page_icon="🧭", layout="wide")
st.title("Resume Match Assistant")
st.write("Retrieve relevant resume sections and summarize job-related evidence for human review.")

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Gemini API key",
        value=configured_api_key(),
        type="password",
        help="Alternatively set GEMINI_API_KEY in the environment or Streamlit secrets.",
    ).strip()
    database_path = st.text_input("Chroma database folder", value=str(DEFAULT_DB_PATH)).strip()
    embedding_model = st.text_input("Embedding model", value=DEFAULT_EMBEDDING_MODEL).strip()
    chat_model = st.text_input("Gemini chat model", value=DEFAULT_CHAT_MODEL).strip()
    result_count = st.slider("Resume sections to retrieve", min_value=1, max_value=10, value=3)

question = st.text_area(
    "Job description",
    placeholder="Paste the role requirements and responsibilities here.",
    height=180,
)

if st.button("Find relevant resume evidence", type="primary", use_container_width=True):
    if not api_key:
        st.error("Set GEMINI_API_KEY or enter a key in the sidebar.")
    elif not question.strip():
        st.warning("Enter a job description first.")
    elif not database_path.strip() or not embedding_model or not chat_model:
        st.error("Check the database folder and model names in Settings.")
    else:
        try:
            with st.spinner("Retrieving relevant resume sections…"):
                matches = query_collection(database_path, question.strip(), api_key, embedding_model, result_count)
            if not matches:
                st.info("The resume collection is empty. Index resume PDFs in the knowledge base app first.")
            else:
                with st.spinner("Summarizing job-related evidence…"):
                    answer = summarize_matches(question.strip(), matches, api_key, chat_model)
                st.subheader("Evidence summary")
                st.markdown(answer.content if hasattr(answer, "content") else str(answer))
                st.caption("Use this summary to guide human review. Verify details against each original resume.")
                st.subheader("Retrieved resume sections")
                for index, match in enumerate(matches, start=1):
                    source = match["metadata"].get("source", f"Resume section {index}")
                    distance = match["distance"]
                    title = f"{index}. {source}"
                    if distance is not None:
                        title += f" · distance {distance:.4f}"
                    with st.expander(title, expanded=index == 1):
                        st.json(match["metadata"])
                        st.markdown(match["document"] or "*(No text stored for this result.)*")
        except Exception as exc:
            st.error("The resume review failed. Check the API key, model names, database path, and network connection.")
            safe_message = str(exc).replace(api_key, "[redacted]") if api_key else str(exc)
            st.caption(f"{type(exc).__name__}: {safe_message}")




from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

import chromadb
import streamlit as st
from langchain.embeddings import init_embeddings
from langchain_docling.loader import DoclingLoader, ExportType

ROOT = Path(__file__).resolve().parent
DEFAULT_FOLDER = ROOT / "fake-resumes"
DEFAULT_DB_PATH = ROOT / "knowledge_base"
COLLECTION_NAME = "resumes"
DEFAULT_EMBEDDING_MODEL = "google_genai:gemini-embedding-2"


def get_api_key() -> str:
    try:
        configured = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        configured = ""
    return str(configured or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()


def find_pdfs(folder_text: str) -> list[Path]:
    folder = Path(folder_text).expanduser()
    if not folder.is_dir():
        return []
    return sorted(path.resolve() for path in folder.glob("*.pdf") if path.is_file())


def scalar_metadata(metadata: dict[str, Any], source_name: str) -> dict[str, str | int | float | bool]:
    clean: dict[str, str | int | float | bool] = {"source": source_name}
    for key, value in metadata.items():
        key = str(key)
        if key == "source" or value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            clean[key] = value
        else:
            clean[key] = str(value)
    return clean


def stable_id(source_name: str, content: str, section: int) -> str:
    return hashlib.sha256(f"{source_name}\0{section}\0{content}".encode("utf-8")).hexdigest()


def extract_documents(pdf_paths: list[str]):
    return DoclingLoader(pdf_paths, export_type=ExportType.MARKDOWN).load()


def get_collection(database_path: str):
    db_path = Path(database_path).expanduser().resolve()
    db_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(db_path))
    return client.get_or_create_collection(COLLECTION_NAME)


def index_documents(documents: list[Any], pdf_paths: list[str], api_key: str, model_name: str, database_path: str) -> int:
    texts: list[str] = []
    ids: list[str] = []
    metadatas: list[dict[str, str | int | float | bool]] = []
    fallback_names = [Path(path).name for path in pdf_paths]
    section_counts: dict[str, int] = {}

    for index, document in enumerate(documents):
        content = (getattr(document, "page_content", "") or "").strip()
        if not content:
            continue
        metadata = dict(getattr(document, "metadata", {}) or {})
        source_value = metadata.get("source") or metadata.get("file_path")
        source_name = Path(str(source_value)).name if source_value else fallback_names[min(index, len(fallback_names) - 1)]
        section = section_counts.get(source_name, 0)
        section_counts[source_name] = section + 1
        texts.append(content)
        ids.append(stable_id(source_name, content, section))
        metadatas.append(scalar_metadata(metadata, source_name))

    if not texts:
        raise ValueError("No readable text was extracted from the selected PDFs.")
    embedding_model = init_embeddings(model=model_name, api_key=api_key)
    vectors = embedding_model.embed_documents(texts)
    if len(vectors) != len(texts) or any(not vector for vector in vectors):
        raise ValueError("The embedding service returned incomplete vectors.")
    get_collection(database_path).upsert(ids=ids, embeddings=vectors, metadatas=metadatas, documents=texts)
    return len(texts)


def search_resumes(question: str, api_key: str, model_name: str, database_path: str, top_k: int):
    embedding_model = init_embeddings(model=model_name, api_key=api_key)
    vector = embedding_model.embed_query(question)
    collection = get_collection(database_path)
    if collection.count() == 0:
        return []
    results = collection.query(query_embeddings=[vector], n_results=min(top_k, collection.count()), include=["documents", "metadatas", "distances"])
    matches = []
    for index, doc in enumerate((results.get("documents") or [[]])[0]):
        matches.append({
            "document": doc,
            "metadata": (results.get("metadatas") or [[]])[0][index] or {},
            "distance": (results.get("distances") or [[]])[0][index],
        })
    return matches


st.set_page_config(page_title="Resume Search", page_icon="📚", layout="wide")
st.title("Resume Search")
st.write("Build a local resume knowledge base and search it using Gemini embeddings.")

with st.sidebar:
    st.header("Settings")
    model_name = st.text_input("Embedding model", value=DEFAULT_EMBEDDING_MODEL).strip()
    api_key = st.text_input("Gemini API key", value=get_api_key(), type="password", help="Set GEMINI_API_KEY in the environment or Streamlit secrets.").strip()
    database_path = st.text_input("Chroma database folder", value=str(DEFAULT_DB_PATH)).strip()
    top_k = st.slider("Search results", min_value=1, max_value=10, value=3)

if not api_key:
    st.info("Add your Gemini API key in the sidebar, or set GEMINI_API_KEY in the environment/Streamlit secrets.")

ingest_tab, search_tab = st.tabs(["Build knowledge base", "Search resumes"])
with ingest_tab:
    source = st.radio("PDF source", ["Upload PDFs", "Local folder"], horizontal=True, key="pdf_source")
    pdf_paths: list[str] = []
    temp_dir: tempfile.TemporaryDirectory | None = None
    if source == "Upload PDFs":
        uploads = st.file_uploader("Choose resume PDFs", type=["pdf"], accept_multiple_files=True)
        if uploads:
            temp_dir = tempfile.TemporaryDirectory(prefix="resume_ingest_")
            upload_dir = Path(temp_dir.name)
            for index, upload in enumerate(uploads):
                target = upload_dir / f"{index}_{Path(upload.name).name}"
                target.write_bytes(upload.getvalue())
                pdf_paths.append(str(target))
    else:
        folder_text = st.text_input("Folder containing PDFs", value=str(DEFAULT_FOLDER)).strip()
        if folder_text:
            folder = Path(folder_text).expanduser()
            pdf_paths = [str(path) for path in find_pdfs(folder_text)]
            if not folder.is_dir():
                st.error("That folder does not exist or is not accessible.")
            elif pdf_paths:
                st.caption(f"Found {len(pdf_paths)} PDF file(s).")
            else:
                st.info("No PDF files were found in this folder.")

    if pdf_paths and st.button("Build or update knowledge base", type="primary", use_container_width=True):
        if not api_key:
            st.error("Set GEMINI_API_KEY or enter the key in the sidebar.")
        elif not model_name or not database_path:
            st.error("Enter an embedding model and database folder.")
        else:
            try:
                with st.spinner(f"Extracting {len(pdf_paths)} PDF file(s)…"):
                    documents = extract_documents(pdf_paths)
                with st.spinner("Creating Gemini embeddings and updating Chroma…"):
                    saved_count = index_documents(documents, pdf_paths, api_key, model_name, database_path)
                st.success(f"Saved or updated {saved_count} resume section(s) in the `{COLLECTION_NAME}` collection.")
                st.caption(f"Database: {Path(database_path).expanduser().resolve()}")
            except Exception as exc:
                st.error("Could not build the knowledge base. Check PDF readability, Gemini key/model, network access, and database permissions.")
                st.exception(exc)
            finally:
                if temp_dir is not None:
                    temp_dir.cleanup()

with search_tab:
    question = st.text_area("Job description or search query", placeholder="Example: Python backend engineer with AWS and distributed systems experience")
    if st.button("Search resumes", type="primary", use_container_width=True, key="search_button"):
        if not api_key:
            st.error("Set GEMINI_API_KEY or enter the key in the sidebar.")
        elif not question.strip():
            st.warning("Enter a job description or search query first.")
        elif not database_path.strip():
            st.error("Choose a Chroma database folder.")
        else:
            try:
                with st.spinner("Searching the resume knowledge base…"):
                    matches = search_resumes(question.strip(), api_key, model_name, database_path, top_k)
                if not matches:
                    st.info("The knowledge base is empty. Build it from the first tab.")
                else:
                    for rank, match in enumerate(matches, start=1):
                        metadata = match["metadata"]
                        source_name = metadata.get("source", f"Resume {rank}")
                        distance = match["distance"]
                        with st.expander(f"{rank}. {source_name} · distance {distance:.4f}" if distance is not None else f"{rank}. {source_name}", expanded=rank == 1):
                            st.json(metadata)
                            st.markdown(match["document"])
            except Exception as exc:
                st.error("Search failed. Check that the knowledge base exists, and that the Gemini key/model and database path match the indexing settings.")
                st.exception(exc)

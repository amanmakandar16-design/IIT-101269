from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any

import streamlit as st
from langchain.embeddings import init_embeddings
from langchain_docling.loader import DoclingLoader, ExportType

DEFAULT_FOLDER = Path(__file__).resolve().parent / "fake-resumes"
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "knowledge_base"
COLLECTION_NAME = "resumes"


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
    digest = hashlib.sha256(f"{source_name}\0{section}\0{content}".encode("utf-8")).hexdigest()
    return digest


def load_documents(pdf_paths: list[str]):
    loader = DoclingLoader(pdf_paths, export_type=ExportType.MARKDOWN)
    return loader.load()


def save_to_chroma(
    documents: list[Any],
    pdf_paths: list[str],
    api_key: str,
    model_name: str,
    database_path: str,
) -> tuple[int, str]:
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

    import chromadb

    db = chromadb.PersistentClient(path=str(Path(database_path).expanduser().resolve()))
    collection = db.get_or_create_collection(COLLECTION_NAME)
    collection.upsert(ids=ids, embeddings=vectors, metadatas=metadatas, documents=texts)
    return len(texts), collection.name


st.set_page_config(page_title="Resume Knowledge Base", page_icon="📚", layout="wide")
st.title("Resume Knowledge Base")
st.write("Extract resume PDFs, create Gemini embeddings, and save them in a local Chroma database.")

configured_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
with st.sidebar:
    st.header("Embedding and storage")
    model_name = st.text_input("Embedding model", value="google_genai:gemini-embedding-2").strip()
    api_key = st.text_input(
        "Gemini API key", value=configured_key, type="password",
        help="Uses GEMINI_API_KEY or GOOGLE_API_KEY from the environment by default.",
    ).strip()
    database_path = st.text_input("Chroma database folder", value=str(DEFAULT_DB_PATH)).strip()

source = st.radio("PDF source", ["Upload PDFs", "Local folder"], horizontal=True)
pdf_paths: list[str] = []
temporary_directory: tempfile.TemporaryDirectory | None = None

if source == "Upload PDFs":
    uploaded_files = st.file_uploader("Choose resume PDFs", type=["pdf"], accept_multiple_files=True)
    if uploaded_files:
        temporary_directory = tempfile.TemporaryDirectory(prefix="resume_ingest_")
        upload_dir = Path(temporary_directory.name)
        for index, uploaded in enumerate(uploaded_files):
            safe_name = Path(uploaded.name).name
            target = upload_dir / f"{index}_{safe_name}"
            target.write_bytes(uploaded.getvalue())
            pdf_paths.append(str(target))
else:
    folder_text = st.text_input("Folder containing PDFs", value=str(DEFAULT_FOLDER)).strip()
    if folder_text:
        folder = Path(folder_text).expanduser()
        pdf_paths = [str(path) for path in find_pdfs(folder_text)]
        if not folder.is_dir():
            st.error("That folder does not exist or is not accessible.")
        elif not pdf_paths:
            st.info("No PDF files were found in this folder.")
        else:
            st.caption(f"Found {len(pdf_paths)} PDF file(s).")

if pdf_paths:
    if st.button("Build or update knowledge base", type="primary", use_container_width=True):
        if not model_name:
            st.error("Enter an embedding model name.")
        elif not api_key:
            st.error("Set GEMINI_API_KEY or enter your Gemini API key in the sidebar.")
        elif not database_path:
            st.error("Choose a folder for the persistent Chroma database.")
        else:
            try:
                with st.spinner(f"Extracting {len(pdf_paths)} PDF file(s)…"):
                    documents = load_documents(pdf_paths)
                with st.spinner("Creating embeddings and updating Chroma…"):
                    saved_count, collection_name = save_to_chroma(
                        documents, pdf_paths, api_key, model_name, database_path
                    )
                st.success(
                    f"Saved or updated {saved_count} resume section(s) in "
                    f"the `{collection_name}` collection."
                )
                st.caption(f"Database folder: {Path(database_path).expanduser().resolve()}")
            except Exception as exc:
                st.error("Could not build the resume knowledge base. Check the PDF files, Gemini key/model, and database folder.")
                st.exception(exc)
            finally:
                if temporary_directory is not None:
                    temporary_directory.cleanup()

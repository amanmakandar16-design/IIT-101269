from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import streamlit as st
from langchain_docling.loader import DoclingLoader, ExportType

DEFAULT_FOLDER = Path(__file__).resolve().parent / "fake-resumes"


def discover_pdfs(folder_text: str) -> list[str]:
    folder = Path(folder_text).expanduser()
    if not folder.is_dir():
        return []
    return [str(path.resolve()) for path in sorted(folder.glob("*.pdf"))]


def extract_resumes(pdf_paths: list[str]) -> list[Any]:
    loader = DoclingLoader(pdf_paths, export_type=ExportType.MARKDOWN)
    return loader.load()


st.set_page_config(page_title="Resume PDF Extractor", page_icon="📄", layout="wide")
st.title("Resume PDF Extractor")
st.write("Extract readable Markdown and document metadata from one or more resume PDFs.")

source = st.radio("PDF source", ["Upload PDFs", "Local folder"], horizontal=True)
pdf_paths: list[str] = []
temporary_directory: tempfile.TemporaryDirectory | None = None

if source == "Upload PDFs":
    uploaded_files = st.file_uploader(
        "Choose resume PDFs", type=["pdf"], accept_multiple_files=True
    )
    if uploaded_files:
        temporary_directory = tempfile.TemporaryDirectory(prefix="resume_extract_")
        upload_dir = Path(temporary_directory.name)
        for index, uploaded in enumerate(uploaded_files):
            safe_name = Path(uploaded.name).name
            target = upload_dir / f"{index}_{safe_name}"
            target.write_bytes(uploaded.getvalue())
            pdf_paths.append(str(target))
else:
    folder_text = st.text_input(
        "Folder containing PDFs", value=str(DEFAULT_FOLDER)
    ).strip()
    if folder_text:
        pdf_paths = discover_pdfs(folder_text)
        if not Path(folder_text).expanduser().is_dir():
            st.error("That folder does not exist or is not accessible.")
        elif not pdf_paths:
            st.info("No PDF files were found in this folder.")
        else:
            st.caption(f"Found {len(pdf_paths)} PDF file(s).")

if pdf_paths and st.button("Extract resumes", type="primary", use_container_width=True):
    try:
        with st.spinner(f"Extracting {len(pdf_paths)} PDF file(s)…"):
            documents = extract_resumes(pdf_paths)

        st.success(
            f"Extracted {len(documents)} document section(s) "
            f"from {len(pdf_paths)} PDF file(s)."
        )
        for index, document in enumerate(documents, start=1):
            metadata = dict(getattr(document, "metadata", {}) or {})
            source_value = metadata.get("source") or metadata.get("file_path")
            source_name = Path(str(source_value)).name if source_value else f"Document {index}"
            with st.expander(f"{source_name} — section {index}", expanded=index == 1):
                st.subheader("Metadata")
                st.json(metadata)
                st.subheader("Extracted text")
                content = getattr(document, "page_content", "") or "*(No text extracted)*"
                st.markdown(content)
    except Exception as exc:
        st.error(
            "PDF extraction failed. Check that the files are readable and "
            "Docling dependencies are installed."
        )
        st.exception(exc)
    finally:
        if temporary_directory is not None:
            temporary_directory.cleanup()

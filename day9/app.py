from __future__ import annotations

from pathlib import Path

import streamlit as st

from resume_chatbot import ResumePdfError, ResumeStore, generate_answer

ROOT = Path(__file__).resolve().parent
RESUME_DIRECTORY = ROOT / "fake-resumes"
DATABASE_DIRECTORY = ROOT / "chroma_db"

st.set_page_config(
    page_title="Resume RAG Assistant",
    page_icon="📄",
    layout="wide",
)


@st.cache_resource
def get_store(database_path: str) -> ResumeStore:
    return ResumeStore(database_path)


store = get_store(str(DATABASE_DIRECTORY))
with st.spinner("Preparing the local resume knowledge base…"):
    imported_count, seed_errors = store.seed_directory(RESUME_DIRECTORY)

st.title("Resume RAG Assistant")
st.caption(
    "Ask questions about the resume collection or shortlist candidates for a role. "
    "Resume data and search stay on this computer."
)

if imported_count:
    st.success(f"Added {imported_count} sample resumes to the local Chroma database.")
if seed_errors:
    st.warning("Some sample PDFs could not be indexed:\n\n" + "\n".join(seed_errors))

resumes = store.list_resumes()
with st.sidebar:
    st.header("Resume collection")
    st.metric("Indexed resumes", len(resumes))
    st.caption("Local Chroma database · no API key or external AI service required")
    use_ollama = st.checkbox("Generate answers with local Ollama", value=False)
    ollama_model = st.text_input(
        "Ollama model",
        value="llama3.2",
        disabled=not use_ollama,
        help="Requires Ollama running on this computer with the model already downloaded.",
    )
    if st.button("Clear chat", use_container_width=True):
        st.session_state["messages"] = []
        st.rerun()

chat_tab, shortlist_tab, manage_tab = st.tabs(
    ["Chat with resumes", "Shortlist for a job", "Manage resumes"]
)

with chat_tab:
    st.subheader("Ask the resume collection")
    st.write(
        "Ask about skills, experience, education, projects, or who best matches a role. "
        "Answers include the source resume passage."
    )
    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("For example: Who has experience with AWS and Kubernetes?")
    if question:
        st.session_state["messages"].append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            if not resumes:
                answer = "There are no resumes indexed yet. Add PDF resumes in Manage resumes."
                st.info(answer)
            else:
                matches = store.search(question, top_k=5)
                answer, generation_warning = generate_answer(
                    question,
                    matches,
                    ollama_model.strip() if use_ollama else None,
                )
                if generation_warning:
                    st.warning(generation_warning)
                st.markdown(answer)
        st.session_state["messages"].append({"role": "assistant", "content": answer})

with shortlist_tab:
    st.subheader("Find candidates for a job description")
    job_description = st.text_area(
        "Job description",
        placeholder="Describe the responsibilities, required skills, and experience.",
        height=180,
    )
    result_count = st.slider(
        "Maximum candidates",
        min_value=1,
        max_value=max(1, min(10, len(resumes))),
        value=min(5, max(1, len(resumes))),
    )
    if st.button("Shortlist candidates", type="primary", disabled=not resumes):
        if not job_description.strip():
            st.warning("Enter a job description first.")
        else:
            matches = store.search(job_description, top_k=result_count)
            if not matches:
                st.info("No resumes contained a relevant matching passage.")
            else:
                for rank, match in enumerate(matches, start=1):
                    with st.expander(
                        f"{rank}. {match['candidate_name']} · {match['score']:.0%} match",
                        expanded=rank == 1,
                    ):
                        st.caption(match["file_name"])
                        st.write(match["excerpt"])
    if not resumes:
        st.info("Add PDF resumes in Manage resumes to enable shortlisting.")

with manage_tab:
    st.subheader("Upload, update, and remove resumes")
    uploaded_pdf = st.file_uploader(
        "Choose a resume PDF (an existing filename replaces that resume)",
        type=["pdf"],
        accept_multiple_files=False,
        key="resume_upload",
    )
    if uploaded_pdf and st.button("Add or update resume", type="primary"):
        try:
            saved = store.upsert_pdf(uploaded_pdf.name, uploaded_pdf.getvalue())
        except ResumePdfError as exc:
            st.error(str(exc))
        else:
            st.success(
                f"Indexed {saved['candidate_name']} from {saved['file_name']} "
                f"({saved['chunks']} searchable chunks)."
            )
            st.rerun()

    resumes = store.list_resumes()
    if resumes:
        st.dataframe(
            [
                {
                    "Candidate": resume["candidate_name"],
                    "File": resume["file_name"],
                    "Added / updated": resume["uploaded_at"],
                }
                for resume in resumes
            ],
            use_container_width=True,
            hide_index=True,
        )
        selected_file = st.selectbox(
            "Resume to delete",
            options=[resume["file_name"] for resume in resumes],
        )
        if st.button("Delete selected resume", type="secondary"):
            if store.delete_resume(selected_file):
                st.success(f"Deleted {selected_file} and its Chroma embeddings.")
                st.rerun()
            st.error("That resume was not found in Chroma.")
    else:
        st.info("No resumes are indexed. Upload a PDF above to get started.")

# Resume RAG Assistant

A local Streamlit application for chatting with a resume collection, managing PDF resumes, and shortlisting candidates against a job description. It uses Chroma for persistent vector search and local word/phrase vectorization; resume content is not sent to an external service.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

On first launch, the app indexes the 17 sample PDFs in `fake-resumes` into `chroma_db`. The database persists locally. Add or replace a resume in **Manage resumes** by uploading a PDF; uploading a file with the same name replaces its indexed content. The same tab can delete a resume and its embeddings.

## Chat and shortlisting

Ask a question in **Chat with resumes** or enter a job description in **Shortlist for a job**. Responses show the source filename, match score, and supporting resume text. The local retriever works without an API key, model download, or network connection. Similarity is based on local word and phrase features, so describe relevant skills and experience clearly; results assist human review and are not hiring decisions.

For generated answers, optionally install and run Ollama locally, download a model (for example, `ollama pull llama3.2`), then enable **Generate answers with local Ollama** in the sidebar. Resume excerpts are sent only to the Ollama service on `localhost`; if it is unavailable, the app displays the retrieval-based answer and an explicit warning.

Run the focused checks with:

```powershell
python -m unittest discover -s tests -v
```

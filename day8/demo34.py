from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
import streamlit as st
from langchain_openai import OpenAIEmbeddings

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "nomic-embed-text:v1.5"
DEFAULT_SENTENCES = [
    "I love football",
    "Soccer is my favorite sport",
    "Messi talks Spanish",
]


@st.cache_resource(show_spinner=False)
def get_embedding_model(base_url: str, model_name: str, api_key: str) -> OpenAIEmbeddings:
    """Cache one embeddings client per endpoint/model/credential combination."""
    return OpenAIEmbeddings(
        base_url=base_url.rstrip("/"),
        api_key=api_key,
        model=model_name,
        check_embedding_ctx_length=False,
    )


def cosine_similarity_matrix(vectors: Any) -> np.ndarray:
    """Compute pairwise cosine similarity, safely handling zero vectors."""
    array = np.asarray(vectors, dtype=np.float64)
    if array.ndim != 2 or array.shape[0] == 0 or array.shape[1] == 0:
        raise ValueError("The embedding service returned empty or invalid vectors.")
    if not np.isfinite(array).all():
        raise ValueError("The embedding service returned non-finite values.")

    norms = np.linalg.norm(array, axis=1, keepdims=True)
    normalized = np.divide(array, norms, out=np.zeros_like(array), where=norms > 0)
    return normalized @ normalized.T


st.set_page_config(page_title="Local Sentence Similarity", page_icon="🔎", layout="wide")
st.title("Local Sentence Similarity")
st.write(
    "Compare sentence meaning with embeddings from a local Ollama server. "
    "Scores closer to 1 indicate greater semantic similarity."
)

with st.sidebar:
    st.header("Embedding service")
    base_url = st.text_input("OpenAI-compatible base URL", value=DEFAULT_BASE_URL).strip()
    model_name = st.text_input("Embedding model", value=DEFAULT_MODEL).strip()
    api_key = st.text_input("API key", value="dummy-key", type="password")
    st.caption("For Ollama, start the server and make sure the selected model is available.")

st.subheader("Sentences")
st.caption("Enter between 2 and 10 non-empty sentences.")
sentences: list[str] = []
for index in range(5):
    default = DEFAULT_SENTENCES[index] if index < len(DEFAULT_SENTENCES) else ""
    value = st.text_input(
        f"Sentence {index + 1}", value=default, key=f"demo34_sentence_{index + 1}"
    ).strip()
    if value:
        sentences.append(value)

extra_count = st.number_input(
    "Additional sentence fields", min_value=0, max_value=5, value=0, step=1
)
for index in range(int(extra_count)):
    value = st.text_input(
        f"Additional sentence {index + 1}", key=f"demo34_extra_{index + 1}"
    ).strip()
    if value:
        sentences.append(value)

if st.button("Compare sentences", type="primary", use_container_width=True):
    if len(sentences) < 2:
        st.error("Enter at least two non-empty sentences before comparing.")
    elif not base_url or not model_name or not api_key:
        st.error("Base URL, model name, and API key must all be filled in.")
    else:
        try:
            with st.spinner("Requesting embeddings from the local service…"):
                embedding_client = get_embedding_model(base_url, model_name, api_key)
                vectors = embedding_client.embed_documents(sentences)
                similarities = cosine_similarity_matrix(vectors)

            labels = [f"Sentence {i + 1}" for i in range(len(sentences))]
            table = {
                "Sentence": labels,
                **{
                    label: [float(score) for score in similarities[:, column]]
                    for column, label in enumerate(labels)
                },
            }
            st.subheader("Pairwise similarity")
            st.dataframe(table, hide_index=True, use_container_width=True)

            st.subheader("Sentence pairs")
            for first, second in combinations(range(len(sentences)), 2):
                score = float(similarities[first, second])
                with st.expander(
                    f"Sentence {first + 1} ↔ Sentence {second + 1}: {score:.3f}"
                ):
                    left, right = st.columns(2)
                    left.write(sentences[first])
                    right.write(sentences[second])
                    st.progress(float(np.clip((score + 1) / 2, 0, 1)))
                    st.caption(f"Cosine similarity: {score:.4f}")

            with st.expander("Embedding details"):
                st.write(f"Model: `{model_name}`")
                st.write(f"Dimensions: {len(vectors[0])}")
                st.write("First sentence, first four values:")
                st.code(np.array2string(np.asarray(vectors[0][:4]), precision=5))
        except Exception as exc:
            st.error("Could not get embeddings from the configured service.")
            st.info(
                "Check that the server is running, the URL is correct, and the model "
                "is available. Ollama users can pull it with: `ollama pull "
                f"{model_name or DEFAULT_MODEL}`."
            )
            st.exception(exc)

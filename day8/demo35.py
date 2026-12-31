from __future__ import annotations

import os
from itertools import combinations
from typing import Any

import numpy as np
import streamlit as st
from langchain_google_genai import GoogleGenerativeAIEmbeddings

DEFAULT_MODEL = "gemini-embedding-2"
DEFAULT_SENTENCES = [
    "I love football",
    "Soccer is my favorite sport",
    "Messi talks Spanish",
]


@st.cache_resource(show_spinner=False)
def get_embedding_model(model_name: str, api_key: str) -> GoogleGenerativeAIEmbeddings:
    """Cache a Gemini embeddings client for the selected model and key."""
    return GoogleGenerativeAIEmbeddings(model=model_name, google_api_key=api_key)


def cosine_similarity_matrix(vectors: Any) -> np.ndarray:
    """Compute pairwise cosine similarity with validation and zero-vector safety."""
    array = np.asarray(vectors, dtype=np.float64)
    if array.ndim != 2 or array.shape[0] == 0 or array.shape[1] == 0:
        raise ValueError("Google returned empty or invalid embedding vectors.")
    if not np.isfinite(array).all():
        raise ValueError("Google returned non-finite values in the embeddings.")

    norms = np.linalg.norm(array, axis=1, keepdims=True)
    normalized = np.divide(array, norms, out=np.zeros_like(array), where=norms > 0)
    return normalized @ normalized.T


st.set_page_config(page_title="Gemini Sentence Similarity", page_icon="🔎", layout="wide")
st.title("Gemini Sentence Similarity")
st.write(
    "Compare sentence meaning using Google Gemini embeddings. Similarity scores "
    "closer to 1 indicate greater semantic similarity."
)

configured_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
with st.sidebar:
    st.header("Embedding settings")
    model_name = st.text_input("Gemini embedding model", value=DEFAULT_MODEL).strip()
    api_key = st.text_input(
        "Gemini API key",
        value=configured_key,
        type="password",
        help="Reads GEMINI_API_KEY or GOOGLE_API_KEY from the environment by default.",
    ).strip()
    st.caption("Create or manage a Gemini API key in Google AI Studio.")

st.subheader("Sentences")
st.caption("Enter between 2 and 10 non-empty sentences.")
sentences: list[str] = []
for index in range(5):
    default = DEFAULT_SENTENCES[index] if index < len(DEFAULT_SENTENCES) else ""
    value = st.text_input(
        f"Sentence {index + 1}", value=default, key=f"demo35_sentence_{index + 1}"
    ).strip()
    if value:
        sentences.append(value)

extra_count = st.number_input(
    "Additional sentence fields", min_value=0, max_value=5, value=0, step=1
)
for index in range(int(extra_count)):
    value = st.text_input(
        f"Additional sentence {index + 1}", key=f"demo35_extra_{index + 1}"
    ).strip()
    if value:
        sentences.append(value)

if st.button("Compare sentences", type="primary", use_container_width=True):
    if len(sentences) < 2:
        st.error("Enter at least two non-empty sentences before comparing.")
    elif not model_name:
        st.error("Enter a Gemini embedding model name.")
    elif not api_key:
        st.error(
            "No Gemini API key was found. Set GEMINI_API_KEY (or GOOGLE_API_KEY) "
            "and restart Streamlit, or enter the key in the sidebar."
        )
    else:
        try:
            with st.spinner("Requesting embeddings from Google Gemini…"):
                embedding_client = get_embedding_model(model_name, api_key)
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
                st.write(f"Embedding dimensions: {len(vectors[0])}")
                st.write("First sentence, first four values:")
                st.code(np.array2string(np.asarray(vectors[0][:4]), precision=5))
        except Exception as exc:
            st.error("Google Gemini could not generate the requested embeddings.")
            st.info(
                "Check the API key, model name, Google AI API access, and account quota. "
                "The configured model is `gemini-embedding-2`."
            )
            st.exception(exc)

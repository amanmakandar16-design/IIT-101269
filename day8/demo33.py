from __future__ import annotations

from itertools import combinations

import numpy as np
import streamlit as st
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
DEFAULT_SENTENCES = [
    "I love Football.",
    "Soccer is my favorite sport.",
    "I like ice cream.",
]


@st.cache_resource(show_spinner="Loading the sentence embedding model…")
def load_model() -> SentenceTransformer:
    """Load the model once per Streamlit server process."""
    return SentenceTransformer(MODEL_NAME)


def cosine_similarity_matrix(vectors: np.ndarray) -> np.ndarray:
    """Return cosine similarities, treating zero-length vectors safely."""
    vectors = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    normalized = np.divide(vectors, norms, out=np.zeros_like(vectors), where=norms > 0)
    return normalized @ normalized.T


st.set_page_config(page_title="Sentence Similarity", page_icon="🔎", layout="wide")
st.title("Sentence Similarity Explorer")
st.write(
    "Compare the meaning of sentences using embeddings from "
    f"`{MODEL_NAME}`. Similarity scores range from -1 to 1; higher scores mean "
    "the sentences are more semantically similar."
)

st.subheader("Sentences")
st.caption("Enter between 2 and 10 non-empty sentences.")

sentences: list[str] = []
for index in range(5):
    default = DEFAULT_SENTENCES[index] if index < len(DEFAULT_SENTENCES) else ""
    value = st.text_input(
        f"Sentence {index + 1}", value=default, key=f"sentence_{index + 1}"
    ).strip()
    if value:
        sentences.append(value)

extra_count = st.number_input(
    "Additional sentences (optional)", min_value=0, max_value=5, value=0, step=1
)
for index in range(int(extra_count)):
    value = st.text_input(
        f"Additional sentence {index + 1}", key=f"extra_sentence_{index + 1}"
    ).strip()
    if value:
        sentences.append(value)

if st.button("Compare sentences", type="primary", use_container_width=True):
    if len(sentences) < 2:
        st.error("Please enter at least two non-empty sentences.")
    else:
        try:
            with st.spinner("Creating embeddings and comparing sentences…"):
                model = load_model()
                vectors = model.encode(
                    sentences,
                    convert_to_numpy=True,
                    normalize_embeddings=False,
                    show_progress_bar=False,
                )
                similarities = cosine_similarity_matrix(vectors)

            st.subheader("Pairwise similarity")
            labels = [f"Sentence {i + 1}" for i in range(len(sentences))]
            table = {
                "Sentence": labels,
                **{
                    label: [float(score) for score in similarities[:, column]]
                    for column, label in enumerate(labels)
                },
            }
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
                st.write(f"Model: `{MODEL_NAME}`")
                st.write(f"Embedding dimensions: {vectors.shape[1]}")
                st.write("The first sentence's first four values:")
                st.code(np.array2string(vectors[0][:4], precision=5))
        except Exception as exc:
            st.error("The model could not be loaded or the comparison failed.")
            st.info(
                "Check your internet connection on the first run and confirm the "
                "dependencies are installed. Details are shown below."
            )
            st.exception(exc)

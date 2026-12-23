import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

# 1. Load GROQ_API_KEY from your .env file
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# 2. Page setup
st.set_page_config(page_title="Strict Text File Q&A", page_icon="📄")
st.title("📄 Text File Q&A Assistant")
st.caption("Upload a text file (under 4 KB) and ask questions answered strictly from its content.")

# 3. Upload text file
uploaded_file = st.file_uploader("Upload a .txt file (Max 4 KB)", type=["txt"])

if uploaded_file is not None:
    # Enforce the 4 KB (4096 bytes) size limit
    if uploaded_file.size > 4096:
        st.error(f"File is too large ({uploaded_file.size} bytes). Please upload a file under 4 KB (4096 bytes).")
        st.stop()

    # Read the text file content
    context_text = uploaded_file.read().decode("utf-8")

    # Show the text content on screen
    with st.expander("View Uploaded Text", expanded=True):
        st.text(context_text)

    # 4. Ask a question
    question = st.text_input("Ask a question about the text:")

    if st.button("Get Answer") and question:
        if not GROQ_API_KEY:
            st.error("GROQ_API_KEY not found in your .env file.")
            st.stop()

        # 5. Strict rules so the LLM uses ONLY the uploaded text
        system_prompt = (
            "You are a strict question-answering assistant. "
            "Answer the user's question using ONLY the information given in the Context below. "
            "Do NOT use outside knowledge or make guesses. "
            "If the answer is not found in the Context, reply exactly with: "
            "'The provided text does not contain information to answer this question.'"
        )

        user_prompt = f"Context:\n{context_text}\n\nQuestion: {question}"

        # 6. Query Groq LLM (temperature=0.0 stops creativity/hallucination)
        client = Groq(api_key=GROQ_API_KEY)
        with st.spinner("Finding answer from text..."):
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,
            )

        st.subheader("Answer")
        st.success(response.choices[0].message.content)
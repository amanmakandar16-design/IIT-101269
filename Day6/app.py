import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Page configuration
st.set_page_config(page_title="Dual-Backend AI ChatBot", page_icon="🤖", layout="centered")
st.title("🤖 Multi-Backend AI ChatBot")
st.caption("Switch seamlessly between Groq Cloud and Local LLMs (LM Studio / Ollama)")

# --- Sidebar Configuration ---
with st.sidebar:
    st.header("⚙️ Model Settings")
    
    # Provider selection
    provider = st.radio(
        "Select LLM Provider:",
        options=["Groq (Cloud)", "Local LLM (LM Studio / Ollama)"],
        index=0
    )

    st.divider()

    if provider == "Groq (Cloud)":
        if GROQ_API_KEY:
            st.success("✅ Groq API Key loaded from `.env`")
        else:
            st.error("❌ `GROQ_API_KEY` not found in `.env`")

        model_name = st.selectbox(
            "Select Groq Model",
            options=[
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
                "qwen/qwen3.8-27b"
            ]
        )
    else:
        local_base_url = st.text_input(
            "Local Server Base URL",
            value="http://localhost:1234/v1",
            help="LM Studio default: http://localhost:1234/v1 | Ollama default: http://localhost:11434/v1"
        )
        model_name = st.text_input(
            "Local Model Name",
            value="local-model",
            help="For LM Studio, 'local-model' works automatically. For Ollama, enter e.g. 'llama3.2'."
        )

    st.divider()
    
    # Button to clear chat history
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# --- Initialize Chat History ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Display Complete Chat History ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "provider" in message:
            st.caption(f"Generated via {message['provider']}")

# --- Helper Function to Query LLMs ---
def get_llm_response(messages_history, selected_provider, model):
    # Format messages cleanly (only role and content) for the API
    api_messages = [{"role": m["role"], "content": m["content"]} for m in messages_history]

    if selected_provider == "Groq (Cloud)":
        if not GROQ_API_KEY:
            st.error("GROQ_API_KEY is missing. Please check your .env file.")
            st.stop()
        client = Groq(api_key=GROQ_API_KEY)
        completion = client.chat.completions.create(
            model=model,
            messages=api_messages,
            temperature=0.7,
        )
        return completion.choices[0].message.content
    else:
        # Uses OpenAI SDK pointed at LM Studio / Ollama local server
        client = OpenAI(base_url=local_base_url, api_key="not-needed")
        completion = client.chat.completions.create(
            model=model,
            messages=api_messages,
            temperature=0.7,
        )
        return completion.choices[0].message.content

# --- Handle User Input ---
if prompt := st.chat_input("Ask a question..."):
    # 1. Display user message and append to state
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Generate and display assistant response
    with st.chat_message("assistant"):
        provider_label = f"{provider} • `{model_name}`"
        with st.spinner(f"Thinking using {provider}..."):
            try:
                response_text = get_llm_response(
                    st.session_state.messages, provider, model_name
                )
                st.markdown(response_text)
                st.caption(f"Generated via {provider_label}")

                # 3. Save assistant response to session state
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response_text,
                    "provider": provider_label
                })
            except Exception as e:
                st.error(f"Error communicating with {provider}: {e}")
import json
import os
from typing import Any

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from library_tools import LIBRARY_TOOLS, execute_tool_call


load_dotenv()
MODEL_NAME = "openai/gpt-oss-20b"
MAX_TOOL_ROUNDS = 5
SYSTEM_PROMPT = (
    "You are a library assistant for a local demo library. Use the provided "
    "tools for every book search, availability check, issue, and return. Never "
    "guess or invent book records, availability, or loan results. Search by "
    "title first and use the returned book_id for later actions. For issuing "
    "or returning a book, require both the exact book_id and student_id; never "
    "invent a student ID. Clearly report tool errors and confirm actions only "
    "when the tool succeeds. This demo has no student authentication."
)


def _tool_message(tool_call: Any) -> dict[str, Any]:
    return {
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(
            execute_tool_call(
                tool_call.function.name,
                tool_call.function.arguments,
            )
        ),
    }


def answer_question(client: Groq, conversation: list[dict[str, str]]) -> str:
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *conversation,
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=LIBRARY_TOOLS,
            tool_choice="auto",
            temperature=0,
        )
        assistant_message = response.choices[0].message
        tool_calls = assistant_message.tool_calls or []
        if not tool_calls:
            if not assistant_message.content:
                raise RuntimeError("The assistant returned an empty response.")
            return assistant_message.content

        messages.append(
            {
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": tool_call.function.arguments,
                        },
                    }
                    for tool_call in tool_calls
                ],
            }
        )
        messages.extend(_tool_message(tool_call) for tool_call in tool_calls)

    raise RuntimeError("The assistant exceeded the maximum number of tool calls.")


def main() -> None:
    st.set_page_config(page_title="Library Assistant", page_icon="📚")
    st.title("📚 Library Assistant")
    st.warning(
        "This is a local demo library. It does not verify student identities."
    )
    st.caption(
        "Search for books, check availability, or issue and return books using "
        "the exact book ID and student ID."
    )

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        st.error(
            "GROQ_API_KEY is missing. Add it to a .env file beside app.py "
            "before starting the assistant."
        )
        st.stop()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    with st.sidebar:
        st.subheader("Demo catalog")
        st.write("Search by book title to find its book ID.")
        st.caption("Book records and loans are stored locally in library.json.")
        if st.button("Clear conversation"):
            st.session_state.messages = []
            st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask about a book or library loan..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Checking the library..."):
                try:
                    response = answer_question(
                        Groq(api_key=api_key),
                        st.session_state.messages,
                    )
                except (OSError, ValueError, RuntimeError) as error:
                    st.error(f"Could not answer the question: {error}")
                    return
                except Exception as error:
                    st.error(f"Could not contact the Groq assistant: {error}")
                    return

            st.markdown(response)
            st.session_state.messages.append(
                {"role": "assistant", "content": response}
            )


if __name__ == "__main__":
    main()

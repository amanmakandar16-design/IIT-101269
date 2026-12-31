import json
import os
from typing import Any

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from student_tools import STUDENT_TOOLS, execute_tool_call


load_dotenv()
MODEL_NAME = "openai/gpt-oss-20b"
MAX_TOOL_ROUNDS = 5
SYSTEM_PROMPT = (
    "You are a student assistant. Use the provided tools to answer questions about "
    "students. Never guess or invent student details, marks, percentages, or results. "
    "Use a student's roll number to look them up. Call only the tools needed for the "
    "question, then explain the tool results clearly. The pass rule is that every "
    "subject mark must be at least 40 out of 100."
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


def answer_question(
    client: Groq, conversation: list[dict[str, str]]
) -> str:
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *conversation,
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=STUDENT_TOOLS,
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
    st.set_page_config(page_title="Student Assistant", page_icon="🎓")
    st.title("🎓 Student Assistant")
    st.caption(
        "Ask about a student's details, marks, percentage, or pass/fail result "
        "using their roll number."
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
        st.subheader("Try asking")
        st.write("What are the marks and result for roll number 1001?")
        st.caption("The demo records are in students.csv.")
        if st.button("Clear conversation"):
            st.session_state.messages = []
            st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask about a student by roll number..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Checking student records..."):
                try:
                    response = answer_question(
                        Groq(api_key=api_key),
                        st.session_state.messages,
                    )
                except (ValueError, RuntimeError) as error:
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

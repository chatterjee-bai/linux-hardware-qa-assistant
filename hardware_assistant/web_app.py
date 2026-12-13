
import streamlit as st

from hardware_assistant.agent import (
    answer_question,
    get_hardware_summary,
)


st.set_page_config(
    page_title="Linux Hardware Q&A Assistant",
    page_icon="💻",
    layout="centered",
)

st.title("💻 Linux Hardware Q&A Assistant")

st.write(
    "Ask questions about your Linux laptop's CPU, memory, "
    "storage, and connected hardware."
)

st.info(
    "This assistant uses read-only system inspection tools. "
    "It does not execute arbitrary shell commands."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Hardware Information")

    if st.button("Inspect my hardware"):
        with st.spinner("Collecting hardware information..."):
            summary = get_hardware_summary()
            st.json(summary)

    st.caption(
        "Hardware inspection is performed using a fixed "
        "allow-list of read-only commands."
    )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input(
    "Ask something about your Linux laptop..."
)

if question:
    st.session_state.messages.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = answer_question(question)

        st.markdown(answer)

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
    })

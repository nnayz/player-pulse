"""Dashboard page: Ask AI — natural-language queries via the LangChain agent."""

import streamlit as st

from player_pulse.config import ANTHROPIC_API_KEY

st.set_page_config(page_title="Ask AI", page_icon="🤖", layout="wide")
st.title("🤖 Ask the AI Analyst")
st.caption("Powered by Claude (claude-sonnet-4-5) via LangChain")

if not ANTHROPIC_API_KEY:
    st.error(
        "ANTHROPIC_API_KEY is not set. "
        "Copy `.env.example` to `.env`, add your key, and restart the dashboard."
    )
    st.stop()

# example questions
st.markdown("**Example questions you can ask:**")
examples = [
    "What was DAU last week?",
    "Which acquisition channel has the best D7 retention?",
    "Did anything weird happen with purchases in March?",
    "Who are our top 10 spenders and what's their favourite content?",
    "What's the conversion rate from tutorial to first purchase?",
]
for q in examples:
    if st.button(q, key=q):
        st.session_state["question"] = q

st.divider()

# chat interface
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sql"):
            with st.expander("SQL queries used"):
                for sql in msg["sql"]:
                    st.code(sql, language="sql")

question = st.chat_input("Ask a question about Empire Clash players...")
if "question" in st.session_state:
    question = st.session_state.pop("question")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                from player_pulse.agent.analyst import ask
                result = ask(question)
                answer = result["answer"]
                sql_queries = result["sql"]
            except Exception as e:
                answer = f"Error: {e}"
                sql_queries = []

        st.markdown(answer)
        if sql_queries:
            with st.expander("SQL queries used"):
                for sql in sql_queries:
                    st.code(sql, language="sql")

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "sql": sql_queries,
    })

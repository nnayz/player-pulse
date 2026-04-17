"""LangChain agent definition — the Empire Clash game analyst."""

from __future__ import annotations

from collections.abc import Generator

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from player_pulse.agent.prompts import SYSTEM_PROMPT
from player_pulse.agent.tools import ALL_TOOLS
from player_pulse.config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL


def build_agent():
    if not ANTHROPIC_API_KEY:
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )

    llm = ChatAnthropic(
        model=ANTHROPIC_MODEL,
        anthropic_api_key=ANTHROPIC_API_KEY,
        temperature=0,
        max_tokens=4096,
    )

    agent = create_react_agent(
        model=llm,
        tools=ALL_TOOLS,
        state_modifier=SYSTEM_PROMPT,
    )
    return agent


def ask(question: str) -> dict:
    """Ask the agent a question. Returns {'answer': str, 'sql': list[str]}."""
    agent = build_agent()

    messages = [HumanMessage(content=question)]
    result = agent.invoke({"messages": messages})

    # extract final answer
    final_message = result["messages"][-1]
    answer = final_message.content if hasattr(final_message, "content") else str(final_message)

    # extract any SQL that was run
    sql_queries: list[str] = []
    for msg in result["messages"]:
        if hasattr(msg, "tool_calls"):
            for tc in msg.tool_calls:
                if tc.get("name") == "run_sql":
                    sql_queries.append(tc["args"].get("query", ""))

    return {"answer": answer, "sql": sql_queries}


def ask_streaming(question: str) -> Generator[str, None, None]:
    """Stream the agent response token by token (for Streamlit)."""
    agent = build_agent()
    messages = [HumanMessage(content=question)]

    for chunk in agent.stream({"messages": messages}, stream_mode="values"):
        last_msg = chunk["messages"][-1]
        if hasattr(last_msg, "content") and isinstance(last_msg.content, str):
            yield last_msg.content

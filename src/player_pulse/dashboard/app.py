"""Streamlit entrypoint for the Player Pulse dashboard."""

import streamlit as st

st.set_page_config(
    page_title="Player Pulse — Empire Clash Analytics",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🎮 Player Pulse")
st.subheader("Empire Clash Analytics Platform")

st.markdown("""
Welcome to **Player Pulse**, the AI-native analytics dashboard for Empire Clash.

Use the sidebar to navigate between pages:

| Page | Description |
|------|-------------|
| **Overview** | Daily/weekly/monthly active users and headline KPIs |
| **Retention** | D1/D7/D30 curves, cohort heatmap, retention by channel |
| **Funnels** | Tutorial completion and first-purchase funnels |
| **Monetization** | ARPU, ARPPU, revenue breakdown by persona and offer |
| **Ask AI** | Natural-language queries powered by Claude |
| **Personalization** | Player segments and tailored offer recommendations |

---
*Powered by DuckDB · dbt · LangChain · Anthropic Claude*
""")

st.sidebar.success("Select a page above to get started.")

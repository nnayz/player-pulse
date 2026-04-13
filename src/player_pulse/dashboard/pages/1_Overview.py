"""Dashboard page: Overview — DAU/WAU/MAU and headline KPIs."""

import duckdb
import plotly.express as px
import streamlit as st

from player_pulse.config import DUCKDB_PATH
from player_pulse.dashboard.components import kpi_row, no_data_message

st.set_page_config(page_title="Overview", page_icon="📊", layout="wide")
st.title("📊 Overview")


@st.cache_data(ttl=300)
def load_overview_data():
    try:
        conn = duckdb.connect(str(DUCKDB_PATH), read_only=True)

        kpis = conn.execute("""
            SELECT
                COUNT(DISTINCT player_id)                                       AS total_players,
                COUNT(DISTINCT CASE WHEN is_paying THEN player_id END)          AS paying_players,
                SUM(total_spent)                                                 AS total_revenue,
                ROUND(SUM(total_spent) / COUNT(DISTINCT player_id), 4)          AS arpu,
                COUNT(DISTINCT CASE WHEN is_churned THEN player_id END)         AS churned_players
            FROM main.dim_players
        """).fetchone()

        dau = conn.execute("""
            SELECT
                session_start::DATE AS date,
                COUNT(DISTINCT player_id) AS dau
            FROM main.fct_sessions
            GROUP BY date
            ORDER BY date
        """).df()

        conn.close()
        return kpis, dau
    except Exception:
        return None, None


kpis, dau_df = load_overview_data()

if kpis is None:
    no_data_message()
else:
    total_players, paying_players, total_revenue, arpu, churned_players = kpis
    conversion_rate = round(paying_players / max(total_players, 1) * 100, 2) if total_players else 0

    kpi_row([
        {"label": "Total Players", "value": f"{total_players:,}"},
        {"label": "Paying Players", "value": f"{paying_players:,}"},
        {"label": "Total Revenue", "value": f"${total_revenue:,.2f}"},
        {"label": "ARPU", "value": f"${arpu:.4f}"},
        {"label": "Conversion Rate", "value": f"{conversion_rate:.2f}%"},
        {"label": "Churned Players", "value": f"{churned_players:,}"},
    ])

    st.divider()
    st.subheader("Daily Active Users (DAU)")

    if dau_df is not None and not dau_df.empty:
        # add 7-day rolling average
        dau_df["dau_7d_avg"] = dau_df["dau"].rolling(7, min_periods=1).mean().round(0)

        fig = px.line(
            dau_df, x="date", y=["dau", "dau_7d_avg"],
            labels={"value": "Players", "date": "Date", "variable": "Series"},
            title="Daily Active Users with 7-day Rolling Average",
            template="plotly_white",
        )
        fig.update_layout(legend_title_text="")
        st.plotly_chart(fig, use_container_width=True)

        # WAU / MAU summary
        col1, col2 = st.columns(2)
        last7 = dau_df.tail(7)
        last30 = dau_df.tail(30)
        with col1:
            st.metric("Last 7-day Avg DAU", f"{last7['dau'].mean():.0f}")
        with col2:
            st.metric("Last 30-day Avg DAU", f"{last30['dau'].mean():.0f}")
    else:
        no_data_message("No session data found.")

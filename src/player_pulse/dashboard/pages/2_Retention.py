"""Dashboard page: Retention — D1/D7/D30 curves and cohort heatmap."""

import duckdb
import plotly.express as px
import streamlit as st

from player_pulse.config import DUCKDB_PATH
from player_pulse.dashboard.components import no_data_message, retention_heatmap

st.set_page_config(page_title="Retention", page_icon="🔄", layout="wide")
st.title("🔄 Retention Analysis")


@st.cache_data(ttl=300)
def load_retention_data():
    try:
        conn = duckdb.connect(str(DUCKDB_PATH), read_only=True)

        daily = conn.execute("""
            SELECT
                cohort_date::DATE AS cohort_date,
                day_number,
                AVG(retention_rate) AS retention_rate
            FROM main.mart_retention
            WHERE day_number IN (0, 1, 7, 14, 30)
            GROUP BY cohort_date, day_number
            ORDER BY cohort_date, day_number
        """).df()

        by_channel = conn.execute("""
            WITH d7 AS (
                SELECT
                    p.acquisition_channel,
                    COUNT(DISTINCT p.player_id) AS cohort_size,
                    COUNT(DISTINCT CASE
                        WHEN s.session_start BETWEEN p.registered_at
                             AND (p.registered_at + INTERVAL '7 days')
                        THEN p.player_id END
                    ) AS d7_retained
                FROM main.dim_players p
                LEFT JOIN main.fct_sessions s USING (player_id)
                GROUP BY p.acquisition_channel
            )
            SELECT
                acquisition_channel,
                cohort_size,
                d7_retained,
                ROUND(d7_retained * 100.0 / NULLIF(cohort_size, 0), 2) AS d7_rate
            FROM d7
            ORDER BY d7_rate DESC
        """).df()

        # heatmap data
        heatmap = conn.execute("""
            SELECT
                DATE_TRUNC('month', cohort_date)::DATE AS cohort_month,
                day_number,
                AVG(retention_rate) AS retention_rate
            FROM main.mart_retention
            WHERE day_number IN (0, 1, 7, 14, 30)
            GROUP BY cohort_month, day_number
            ORDER BY cohort_month, day_number
        """).df()

        conn.close()
        return daily, by_channel, heatmap
    except Exception:
        return None, None, None


daily_df, channel_df, heatmap_df = load_retention_data()

if daily_df is None:
    no_data_message()
else:
    tab1, tab2, tab3 = st.tabs(["Retention Curves", "Cohort Heatmap", "By Channel"])

    with tab1:
        st.subheader("Average Retention by Day Number")
        avg = daily_df.groupby("day_number")["retention_rate"].mean().reset_index()
        avg.columns = ["Day", "Retention Rate (%)"]
        fig = px.bar(avg, x="Day", y="Retention Rate (%)", template="plotly_white",
                     title="Average D0/D1/D7/D14/D30 Retention")
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        if heatmap_df is not None and not heatmap_df.empty:
            pivot = heatmap_df.pivot(index="cohort_month", columns="day_number", values="retention_rate")
            pivot.columns = [f"D{int(c)}" for c in pivot.columns]
            pivot = pivot.reset_index()
            retention_heatmap(pivot)
        else:
            no_data_message("No cohort data available.")

    with tab3:
        if channel_df is not None and not channel_df.empty:
            st.subheader("D7 Retention by Acquisition Channel")
            fig = px.bar(channel_df, x="acquisition_channel", y="d7_rate",
                         color="acquisition_channel", template="plotly_white",
                         labels={"d7_rate": "D7 Retention (%)", "acquisition_channel": "Channel"},
                         title="D7 Retention Rate by Acquisition Channel")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(channel_df, use_container_width=True)
        else:
            no_data_message()

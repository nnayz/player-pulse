"""Dashboard page: Monetization — ARPU, ARPPU, revenue breakdown."""

import streamlit as st

from player_pulse.analytics.monetization import (
    get_daily_revenue,
    get_revenue_by_persona,
    get_revenue_summary,
    get_top_offers,
)
from player_pulse.dashboard.components import bar_chart, kpi_row, line_chart, no_data_message

st.set_page_config(page_title="Monetization", page_icon="💰", layout="wide")
st.title("💰 Monetization")


@st.cache_data(ttl=300)
def load_monetization_data():
    try:
        summary = get_revenue_summary()
        by_persona = get_revenue_by_persona()
        top_offers = get_top_offers()
        daily = get_daily_revenue()
        return summary, by_persona, top_offers, daily
    except Exception:
        return None, None, None, None


summary, persona_df, offers_df, daily_df = load_monetization_data()

if summary is None:
    no_data_message()
else:
    kpi_row([
        {"label": "Total Revenue", "value": f"${summary['total_revenue']:,.2f}"},
        {"label": "ARPU", "value": f"${summary['arpu']:.4f}"},
        {"label": "ARPPU", "value": f"${summary['arppu']:.2f}"},
        {"label": "Paying Players", "value": f"{summary['paying_players']:,}"},
        {"label": "Conversion Rate",
         "value": f"{summary['paying_players']/max(summary['total_players'],1)*100:.2f}%"},
    ])

    st.divider()
    tab1, tab2, tab3 = st.tabs(["Daily Revenue", "Revenue by Persona", "Top Offers"])

    with tab1:
        if daily_df is not None and not daily_df.empty:
            daily_df["cumulative_revenue"] = daily_df["daily_revenue"].cumsum()
            line_chart(daily_df, "date", "daily_revenue", title="Daily Revenue (USD)")
            line_chart(daily_df, "date", "cumulative_revenue", title="Cumulative Revenue (USD)")
        else:
            no_data_message("No purchase data found.")

    with tab2:
        if persona_df is not None and not persona_df.empty:
            bar_chart(persona_df, "persona", "total_revenue", title="Revenue by Player Persona",
                      color="persona")
            st.subheader("Detailed breakdown")
            st.dataframe(persona_df, use_container_width=True)
        else:
            no_data_message()

    with tab3:
        if offers_df is not None and not offers_df.empty:
            bar_chart(offers_df, "offer_id", "total_revenue", title="Revenue by Offer",
                      color="offer_id")
            st.dataframe(offers_df, use_container_width=True)
        else:
            no_data_message()

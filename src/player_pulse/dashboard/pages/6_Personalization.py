"""Dashboard page: Personalization — player segments and offer recommendations."""

import plotly.express as px
import streamlit as st

from player_pulse.dashboard.components import no_data_message

st.set_page_config(page_title="Personalization", page_icon="🎯", layout="wide")
st.title("🎯 Player Segmentation & Personalization")


@st.cache_data(ttl=600)
def load_segments():
    try:
        from player_pulse.personalization.segmentation import run_segmentation
        return run_segmentation()
    except Exception:
        return None


segments_df = load_segments()

if segments_df is None or segments_df.empty:
    no_data_message("No segment data available. Run the ETL pipeline first.")
else:
    from player_pulse.personalization.offers import SEGMENT_LABELS, get_offers_for_segment

    st.subheader("Player Segments Overview")

    # summary table
    summary = (
        segments_df.groupby(["segment_id", "segment_name"])
        .agg(
            player_count=("player_id", "count"),
            avg_spend=("total_spent", "mean"),
            avg_sessions=("total_sessions", "mean"),
            paying_share=("is_paying", "mean"),
        )
        .reset_index()
    )
    summary["avg_spend"] = summary["avg_spend"].round(2)
    summary["avg_sessions"] = summary["avg_sessions"].round(1)
    summary["paying_share"] = (summary["paying_share"] * 100).round(1)
    summary.rename(columns={
        "segment_name": "Segment",
        "player_count": "Players",
        "avg_spend": "Avg Spend ($)",
        "avg_sessions": "Avg Sessions",
        "paying_share": "Paying (%)",
    }, inplace=True)
    st.dataframe(summary.drop("segment_id", axis=1), use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.pie(
            summary, names="Segment", values="Players",
            title="Player Distribution by Segment",
            template="plotly_white",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.bar(
            summary, x="Segment", y="Avg Spend ($)",
            color="Segment", title="Average Spend by Segment",
            template="plotly_white",
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    st.subheader("Offer Recommendations by Segment")

    selected_seg_name = st.selectbox("Select a segment:", list(SEGMENT_LABELS.values()))
    seg_id = {v: k for k, v in SEGMENT_LABELS.items()}[selected_seg_name]
    offers = get_offers_for_segment(seg_id)

    for offer in offers:
        with st.expander(f"#{offer.priority} — {offer.title} (${offer.price_usd:.2f})"):
            st.write(offer.description)
            st.caption(f"Offer ID: `{offer.offer_id}`")

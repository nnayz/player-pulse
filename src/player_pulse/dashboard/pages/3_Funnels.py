"""Dashboard page: Funnels — tutorial and purchase funnel analysis."""

import streamlit as st

from player_pulse.analytics.funnels import get_purchase_funnel, get_tutorial_funnel
from player_pulse.dashboard.components import funnel_chart, no_data_message

st.set_page_config(page_title="Funnels", page_icon="🔽", layout="wide")
st.title("🔽 Funnel Analysis")


@st.cache_data(ttl=300)
def load_funnel_data():
    try:
        tutorial = get_tutorial_funnel()
        purchase = get_purchase_funnel()
        return tutorial, purchase
    except Exception:
        return None, None


tutorial_df, purchase_df = load_funnel_data()

if tutorial_df is None:
    no_data_message()
else:
    tab1, tab2 = st.tabs(["Tutorial Funnel", "Purchase Funnel"])

    with tab1:
        st.subheader("Tutorial Completion Funnel")
        if not tutorial_df.empty:
            fig_data = tutorial_df[["step_number", "players_reached"]].copy()
            fig_data["step_number"] = fig_data["step_number"].apply(lambda x: f"Step {x}")
            funnel_chart(fig_data, "step_number", "players_reached",
                         title="Players Completing Each Tutorial Step")

            st.subheader("Step-by-step drop-off")
            st.dataframe(
                tutorial_df[["step_number", "players_reached", "pct_of_registered",
                              "step_retention_pct"]].rename(columns={
                    "step_number": "Step",
                    "players_reached": "Players",
                    "pct_of_registered": "% of Registered",
                    "step_retention_pct": "Step Retention %",
                }),
                use_container_width=True,
            )
        else:
            no_data_message("No tutorial data found.")

    with tab2:
        st.subheader("Registration → Purchase Funnel")
        if purchase_df is not None and not purchase_df.empty:
            funnel_chart(purchase_df, "stage", "cnt",
                         title="Player Lifecycle Conversion Funnel")

            # conversion rates
            stages = purchase_df.set_index("stage")["cnt"].to_dict()
            reg = stages.get("registered", 1)
            tut = stages.get("tutorial_complete", 0)
            init = stages.get("iap_initiated", 0)
            done = stages.get("iap_completed", 0)

            col1, col2, col3 = st.columns(3)
            col1.metric("Tutorial Completion", f"{tut/reg*100:.1f}%")
            col2.metric("IAP Initiation Rate", f"{init/reg*100:.1f}%")
            col3.metric("IAP Completion Rate", f"{done/max(init,1)*100:.1f}%")
        else:
            no_data_message()

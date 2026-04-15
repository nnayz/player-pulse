"""Reusable Streamlit UI components."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def metric_card(label: str, value: str, delta: str | None = None) -> None:
    st.metric(label=label, value=value, delta=delta)


def kpi_row(metrics: list[dict]) -> None:
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            col.metric(
                label=m["label"],
                value=m["value"],
                delta=m.get("delta"),
            )


def line_chart(df: pd.DataFrame, x: str, y: str | list[str], title: str = "") -> None:
    fig = px.line(df, x=x, y=y, title=title, template="plotly_white")
    fig.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig, use_container_width=True)


def bar_chart(
    df: pd.DataFrame, x: str, y: str, title: str = "", color: str | None = None
) -> None:
    fig = px.bar(df, x=x, y=y, title=title, color=color, template="plotly_white")
    fig.update_layout(margin=dict(t=40, b=20))
    st.plotly_chart(fig, use_container_width=True)


def retention_heatmap(pivot_df: pd.DataFrame) -> None:
    day_cols = [c for c in pivot_df.columns if c.startswith("D")]
    if not day_cols:
        st.info("No retention data available yet.")
        return

    z = pivot_df[day_cols].values
    x = day_cols
    y = pivot_df["cohort_month"].astype(str).tolist()

    fig = go.Figure(
        data=go.Heatmap(
            z=z, x=x, y=y,
            colorscale="Blues",
            text=[[f"{v:.1f}%" if v is not None else "" for v in row] for row in z],
            texttemplate="%{text}",
            showscale=True,
        )
    )
    fig.update_layout(
        title="Cohort Retention Heatmap",
        xaxis_title="Days Since Registration",
        yaxis_title="Cohort Month",
        template="plotly_white",
        margin=dict(t=50, b=30),
    )
    st.plotly_chart(fig, use_container_width=True)


def funnel_chart(df: pd.DataFrame, stage_col: str, value_col: str, title: str = "", color_sequence=None) -> None:
    fig = go.Figure(go.Funnel(
        y=df[stage_col].tolist(),
        x=df[value_col].tolist(),
        textinfo="value+percent initial",
    ))
    fig.update_layout(title=title, template="plotly_white")
    st.plotly_chart(fig, use_container_width=True)


def no_data_message(msg: str = "No data available. Run the ETL pipeline first.") -> None:
    st.info(msg)

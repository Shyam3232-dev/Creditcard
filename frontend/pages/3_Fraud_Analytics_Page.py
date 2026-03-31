import os
import json

import pandas as pd
import plotly.express as px
import streamlit as st

# region agent log
import sys
from utils.logging_utils import log_event

log_event(
    hypothesis_id="B_paths",
    location="frontend/pages/3_Fraud_Analytics_Page.py:12",
    message="Analytics page startup context",
    data={"cwd": os.getcwd(), "sys_executable": sys.executable, "sys_path_head": sys.path[:5], "file": __file__},
)
# endregion


st.title("Fraud Analytics")
st.caption("Explore overall fraud patterns, risk score distribution, and model performance.")

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
data_path = os.path.join(project_root, "data", "transactions.csv")
metrics_path = os.path.join(project_root, "models", "training_metrics.json")

# region agent log
log_event(
    hypothesis_id="B_paths",
    location="frontend/pages/3_Fraud_Analytics_Page.py:29",
    message="Computed analytics paths",
    data={"project_root": project_root, "data_path": data_path, "metrics_path": metrics_path},
)
# endregion

if os.path.exists(data_path):
    df = pd.read_csv(data_path)

    st.subheader("Fraud vs. Non-Fraud Counts")
    counts = df["fraud_label"].value_counts().rename(index={0: "Non-Fraud", 1: "Fraud"})
    st.bar_chart(counts)

    st.subheader("Fraud Rate by Merchant Category")
    rate_by_cat = (
        df.groupby("merchant_category")["fraud_label"]
        .mean()
        .sort_values(ascending=False)
        .reset_index()
    )
    fig_cat = px.bar(
        rate_by_cat,
        x="merchant_category",
        y="fraud_label",
        labels={"fraud_label": "Fraud Rate"},
        color="fraud_label",
    )
    st.plotly_chart(fig_cat, width="stretch")
else:
    st.warning("No transactions.csv found. Generate the dataset and retrain the model to see analytics.")

st.subheader("Model Performance Metrics")

if os.path.exists(metrics_path):
    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    st.json(metrics)
else:
    st.info("Training metrics not found. Run the training pipeline to generate them.")


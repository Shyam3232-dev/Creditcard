from typing import Any, Dict, List

import pandas as pd
import streamlit as st

# region agent log
import os
import sys
from utils.logging_utils import log_event

log_event(
    hypothesis_id="A_path",
    location="frontend/pages/2_Bank_Fraud_Dashboard.py:10",
    message="Page import start",
    data={"cwd": os.getcwd(), "sys_executable": sys.executable, "sys_path_head": sys.path[:5], "file": __file__},
)
# endregion

try:
    from frontend.utils_frontend import get_json, post_json
    # region agent log
    log_event(
        hypothesis_id="A_path",
        location="frontend/pages/2_Bank_Fraud_Dashboard.py:23",
        message="Imported frontend.utils_frontend successfully",
        data={},
    )
    # endregion
except ModuleNotFoundError as exc:
    # region agent log
    log_event(
        hypothesis_id="A_path",
        location="frontend/pages/2_Bank_Fraud_Dashboard.py:32",
        message="Import failed; attempting sys.path fix",
        data={"error": str(exc), "sys_path_before": sys.path[:8]},
    )
    # endregion
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from frontend.utils_frontend import get_json, post_json
    # region agent log
    log_event(
        hypothesis_id="A_path",
        location="frontend/pages/2_Bank_Fraud_Dashboard.py:44",
        message="Imported after sys.path fix",
        data={"project_root": project_root, "sys_path_head": sys.path[:5]},
    )
    # endregion


st.title("Bank Fraud Dashboard")
st.caption("Use 'Payment Approval (Bank)' page for approvals. This page remains for fraud triage.")

auth = st.session_state.get("auth")
if not auth or auth.get("role") != "officer":
    st.warning("Please login as a bank officer from the Login page.")
    st.stop()

min_risk = st.slider("Minimum risk score to review", min_value=0, max_value=100, value=40, step=5)

colA, colB = st.columns([1, 2])
with colA:
    if st.button("Retrain model (demo)"):
        result = post_json("/model/retrain", {})
        if result:
            st.success(result.get("message", "Retrained."))

queue = get_json("/review_queue", params={"min_risk_score": min_risk})

if not queue:
    st.info("No transactions to review right now.")
    st.stop()


def make_table_data(queue_data: List[Dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for item in queue_data:
        tx = item["transaction"]
        alert_id = item.get("alert_id")
        alert_status = item.get("alert_status")
        alert_created_at = item.get("alert_created_at")
        rows.append(
            {
                "Alert ID": alert_id,
                "Transaction DB ID": tx["id"],
                "Transaction ID": tx["transaction_id"],
                "Amount": tx["transaction_amount"],
                "Category": tx["merchant_category"],
                "Customer Country": tx["user_location"],
                "Merchant Country": tx["merchant_location"],
                "Risk Score": tx["risk_score"],
                "Risk Category": tx["risk_category"],
                "Tx Status": tx["status"],
                "Alert Status": alert_status,
                "Created At": (alert_created_at if alert_created_at else tx["created_at"]),
            }
        )
    return pd.DataFrame(rows)


table_df = make_table_data(queue)
st.subheader("Suspicious Transactions")
st.dataframe(table_df, width="stretch")

st.subheader("Alert Details & Actions")

selected_tx_id = st.selectbox(
    "Select a transaction to review",
    options=table_df["Transaction DB ID"].tolist(),
)

selected_item = next(i for i in queue if i["transaction"]["id"] == selected_tx_id)
tx = selected_item["transaction"]
reasons = selected_item.get("shap_explanation") or []

col1, col2 = st.columns(2)

with col1:
    st.markdown("**Transaction Details**")
    st.write(
        {
            "Transaction ID": tx["transaction_id"],
            "Amount": tx["transaction_amount"],
            "Merchant Category": tx["merchant_category"],
            "Customer Country": tx["user_location"],
            "Merchant Country": tx["merchant_location"],
            "Device Type": tx["device_type"],
            "Risk Score": tx["risk_score"],
            "Risk Category": tx["risk_category"],
            "Transaction Status": tx["status"],
        }
    )

with col2:
    st.markdown("**Explainable AI – Why was this flagged?**")
    if reasons:
        for r in reasons:
            st.markdown(f"- {r.get('description')} (`{r.get('feature')}` impact: {r.get('impact'):.3f})")
    else:
        st.info("No detailed SHAP explanation available (usually appears for high-risk alerts).")

st.markdown("---")
st.markdown("### Take Action")

officer_name = st.text_input("Officer Name (for audit trail)", value="Officer 1")
notes = st.text_area("Notes (optional)")

action_col1, action_col2 = st.columns(2)
with action_col1:
    if st.button("✅ Approve Transaction"):
        payload = {
            "transaction_id": tx["id"],
            "officer_name": officer_name,
            "notes": notes,
        }
        result = post_json("/approve_transaction", payload)
        if result:
            st.success("Transaction approved. Refresh the page to see updated status.")
with action_col2:
    if st.button("⛔ Block Transaction"):
        payload = {
            "transaction_id": tx["id"],
            "officer_name": officer_name,
            "notes": notes,
        }
        result = post_json("/block_transaction", payload)
        if result:
            st.success("Transaction blocked. Refresh the page to see updated status.")


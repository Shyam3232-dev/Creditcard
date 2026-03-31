from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from frontend.utils_frontend import get_json, post_json


st.title("Payment Approval (Bank)")
st.caption("Review pending/suspicious transactions and approve or block them.")

auth = st.session_state.get("auth")
if not auth or auth.get("role") != "officer":
    st.warning("Please login as a bank officer from the Login page.")
    st.stop()

min_risk = st.slider("Minimum risk score to include", min_value=0, max_value=100, value=40, step=5)

top_left, top_right = st.columns([1, 2])
with top_left:
    if st.button("Retrain model (demo)"):
        result = post_json("/model/retrain", {})
        if result:
            st.success(result.get("message", "Retrain started."))

queue = get_json("/review_queue", params={"min_risk_score": min_risk}) or []

tab_pending, tab_all = st.tabs(["Pending approvals", "All in review queue"])


def _to_rows(queue_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = []
    for item in queue_data:
        tx = item["transaction"]
        rows.append(
            {
                "Tx DB ID": tx["id"],
                "Transaction ID": tx["transaction_id"],
                "Created At": tx["created_at"],
                "Amount": tx["transaction_amount"],
                "Category": tx["merchant_category"],
                "Customer Country": tx["user_location"],
                "Merchant Country": tx["merchant_location"],
                "Risk Score": tx["risk_score"],
                "Risk Category": tx["risk_category"],
                "Status": tx["status"],
                "Alert ID": item.get("alert_id"),
                "Alert Status": item.get("alert_status"),
            }
        )
    return rows


with tab_pending:
    pending = [i for i in queue if i["transaction"]["status"] == "PENDING_VERIFICATION"]
    if not pending:
        st.info("No pending approvals right now.")
    else:
        st.dataframe(pd.DataFrame(_to_rows(pending)), width="stretch")

with tab_all:
    if not queue:
        st.info("No transactions to review right now.")
        st.stop()
    st.dataframe(pd.DataFrame(_to_rows(queue)), width="stretch")

if not queue:
    st.stop()

st.markdown("---")
st.subheader("Review & Decide")

selected_tx_id = st.selectbox(
    "Select transaction",
    options=[i["transaction"]["id"] for i in queue],
)
selected = next(i for i in queue if i["transaction"]["id"] == selected_tx_id)
tx = selected["transaction"]
reasons = selected.get("shap_explanation") or []

col1, col2 = st.columns(2)
with col1:
    st.markdown("**Transaction details**")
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
    st.markdown("**Explainable AI (SHAP reasons)**")
    if reasons:
        for r in reasons:
            st.markdown(f"- {r.get('description')} (`{r.get('feature')}` impact: {r.get('impact'):.3f})")
    else:
        st.info("No SHAP explanation stored (usually for high-risk alerts).")

officer_name = st.text_input("Officer name", value=auth.get("username", "Officer"))
notes = st.text_area("Notes (optional)")

action_col1, action_col2 = st.columns(2)
with action_col1:
    if st.button("✅ Approve"):
        result = post_json(
            "/approve_transaction",
            {"transaction_id": tx["id"], "officer_name": officer_name, "notes": notes},
        )
        if result:
            st.success("Approved. Refresh to see status update.")
with action_col2:
    if st.button("⛔ Block"):
        result = post_json(
            "/block_transaction",
            {"transaction_id": tx["id"], "officer_name": officer_name, "notes": notes},
        )
        if result:
            st.success("Blocked. Refresh to see status update.")


import streamlit as st
import pandas as pd

from frontend.utils_frontend import get_json


st.title("My Payments")
st.caption("View your past payments and those waiting for bank approval.")

auth = st.session_state.get("auth")
if not auth or auth.get("role") != "customer":
    st.warning("Please login as a customer from the Login page.")
    st.stop()

user_id = auth["user_id"]

tab_all, tab_pending = st.tabs(["All Payments", "Waiting for Approval"])

with tab_all:
    data = get_json("/my_transactions", params={"user_id": user_id, "limit": 100}) or []
    if not data:
        st.info("No payments recorded yet.")
    else:
        df = pd.DataFrame(
            [
                {
                    "Transaction ID": t["transaction_id"],
                    "Created At": t["created_at"],
                    "Amount": t["transaction_amount"],
                    "Category": t["merchant_category"],
                    "Customer Country": t["user_location"],
                    "Merchant Country": t["merchant_location"],
                    "Risk Score": t["risk_score"],
                    "Risk Category": t["risk_category"],
                    "Status": t["status"],
                }
                for t in data
            ]
        )
        st.dataframe(df, width="stretch")

with tab_pending:
    data = get_json("/my_transactions", params={"user_id": user_id, "status": "PENDING_VERIFICATION", "limit": 100}) or []
    if not data:
        st.info("You currently have no payments waiting for approval.")
    else:
        df = pd.DataFrame(
            [
                {
                    "Transaction ID": t["transaction_id"],
                    "Created At": t["created_at"],
                    "Amount": t["transaction_amount"],
                    "Category": t["merchant_category"],
                    "Customer Country": t["user_location"],
                    "Merchant Country": t["merchant_location"],
                    "Risk Score": t["risk_score"],
                    "Risk Category": t["risk_category"],
                }
                for t in data
            ]
        )
        st.dataframe(df, width="stretch")


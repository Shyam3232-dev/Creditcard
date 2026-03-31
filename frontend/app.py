import streamlit as st

# region agent log
import os
import sys
from utils.logging_utils import log_event

log_event(
    hypothesis_id="A_path",
    location="frontend/app.py:8",
    message="Streamlit app startup context",
    data={
        "cwd": os.getcwd(),
        "sys_executable": sys.executable,
        "sys_path_head": sys.path[:5],
        "file": __file__,
    },
)
# endregion

st.set_page_config(
    page_title="AI Credit Card Fraud Detection",
    page_icon="💳",
    layout="wide",
)

with st.sidebar:
    st.markdown("### Settings")
    st.session_state["backend_url"] = st.text_input(
        "Backend URL",
        value=st.session_state.get("backend_url", "http://127.0.0.1:8000"),
        help="If your backend runs on a different port, change it here.",
    )

st.title("AI-Based Credit Card Fraud Detection")
st.markdown(
    """
Welcome to the **AI-Based Credit Card Fraud Detection with Virtual Bank Alert System**.

- Use **Login** to access customer or bank officer flows.
- Customers can use the **Customer Payment Page** to simulate credit card payments and see real-time fraud checks.
- Bank officers can use the **Bank Fraud Dashboard** to review and act on suspicious transactions.
- Bank officers can create customers in **User Management**.
- Use the **Fraud Analytics Page** to explore overall fraud patterns and model performance.
"""
)

auth = st.session_state.get("auth")
if auth:
    st.success(f"Signed in as: {auth['username']} ({auth['role']})")
else:
    st.warning("Not signed in. Go to the Login page to begin.")

st.info("Use the navigation in the sidebar to switch between pages.", icon="➡️")


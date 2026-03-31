import streamlit as st

# region agent log
import os
import sys
from utils.logging_utils import log_event

log_event(
    hypothesis_id="A_path",
    location="frontend/pages/1_Customer_Payment_Page.py:6",
    message="Page import start",
    data={"cwd": os.getcwd(), "sys_executable": sys.executable, "sys_path_head": sys.path[:5], "file": __file__},
)
# endregion

try:
    from frontend.utils_frontend import post_json, get_json
    # region agent log
    log_event(
        hypothesis_id="A_path",
        location="frontend/pages/1_Customer_Payment_Page.py:19",
        message="Imported frontend.utils_frontend successfully",
        data={},
    )
    # endregion
except ModuleNotFoundError as exc:
    # region agent log
    log_event(
        hypothesis_id="A_path",
        location="frontend/pages/1_Customer_Payment_Page.py:28",
        message="Import failed; attempting sys.path fix",
        data={"error": str(exc), "sys_path_before": sys.path[:8]},
    )
    # endregion
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from frontend.utils_frontend import post_json, get_json
    # region agent log
    log_event(
        hypothesis_id="A_path",
        location="frontend/pages/1_Customer_Payment_Page.py:40",
        message="Imported after sys.path fix",
        data={"project_root": project_root, "sys_path_head": sys.path[:5]},
    )
    # endregion


def render_status(status: str, risk_score: int) -> None:
    if status == "APPROVED":
        st.success(f"✅ Approved (Risk score: {risk_score})")
    elif status == "PENDING_VERIFICATION":
        st.warning(f"⏳ Pending Verification (Risk score: {risk_score})")
    else:
        st.error(f"⛔ Blocked (Risk score: {risk_score})")


st.title("Customer Payment Portal")
st.caption("Simulate a credit card payment and see real-time fraud detection results.")

auth = st.session_state.get("auth")
if not auth or auth.get("role") != "customer":
    st.warning("Please login as a customer from the Login page.")
    st.stop()

countries = get_json("/countries") or []
country_names = [f"{c['name']} ({c['code']})" for c in countries]
country_code_by_name = {f"{c['name']} ({c['code']})": c["code"] for c in countries}

merchant_categories = get_json("/merchant_categories") or [
    "groceries",
    "electronics",
    "travel",
    "restaurants",
    "online_subscription",
    "gaming",
    "fuel",
    "fashion",
]

with st.form("payment_form"):
    col1, col2 = st.columns(2)
    with col1:
        card_number = st.text_input(
            "Card Number",
            max_chars=16,
            help="For demo, you can enter any card number; it will be logged for this user.",
        )
        amount = st.number_input("Amount", min_value=1.0, max_value=10000.0, value=100.0, step=10.0)
        device_type = st.selectbox("Device Type", ["web", "mobile", "pos_terminal"])
    with col2:
        merchant_category = st.selectbox("Merchant Category", merchant_categories)
        default_home = auth.get("home_country") or "US"
        user_loc_name = st.selectbox(
            "Customer Country",
            options=country_names,
            index=next((i for i, n in enumerate(country_names) if n.endswith(f"({default_home})")), 0)
            if country_names
            else 0,
        )
        merchant_loc_name = st.selectbox("Merchant Country", options=country_names, index=0) if country_names else "US"

    submitted = st.form_submit_button("Submit Payment")

if submitted:
    if not card_number or len(card_number) < 4:
        st.error("Please enter a valid test card number.")
    else:
        # region agent log
        log_event(
            hypothesis_id="G_payment_submit",
            location="frontend/pages/1_Customer_Payment_Page.py:50",
            message="Submitting payment",
            data={
                "amount": float(amount),
                "merchant_category": merchant_category,
                "user_location": country_code_by_name.get(user_loc_name, default_home) if countries else default_home,
                "merchant_location": country_code_by_name.get(merchant_loc_name, "US") if countries else "US",
                "device_type": device_type,
            },
        )
        # endregion
        payload = {
            "card_number": card_number,
            "amount": amount,
            "merchant_category": merchant_category,
            "user_location": country_code_by_name.get(user_loc_name, default_home) if countries else default_home,
            "merchant_location": country_code_by_name.get(merchant_loc_name, "US") if countries else "US",
            "device_type": device_type,
            "user_id": auth["user_id"],
        }
        # region agent log
        log_event(
            hypothesis_id="G_payment_submit",
            location="frontend/pages/1_Customer_Payment_Page.py:70",
            message="Calling post_json",
            data={"endpoint": "/simulate_transaction"},
        )
        # endregion

        try:
            with st.spinner("Processing payment and running fraud checks..."):
                result = post_json("/simulate_transaction", payload)
            # region agent log
            log_event(
                hypothesis_id="G_payment_submit",
                location="frontend/pages/1_Customer_Payment_Page.py:82",
                message="post_json returned",
                data={"result_is_none": result is None, "result_keys": list(result.keys()) if isinstance(result, dict) else None},
            )
            # endregion
        except Exception as exc:
            # region agent log
            log_event(
                hypothesis_id="G_payment_submit",
                location="frontend/pages/1_Customer_Payment_Page.py:93",
                message="post_json raised exception",
                data={"error": str(exc)},
            )
            # endregion
            raise

        if result:
            st.subheader("Transaction Result")
            render_status(result.get("status", ""), result.get("risk_score", 0))
            st.json(
                {
                    "Transaction ID": result.get("transaction_id"),
                    "Fraud Probability": round(result.get("fraud_probability", 0.0), 4),
                    "Risk Category": result.get("risk_category"),
                }
            )


import streamlit as st

from frontend.utils_frontend import post_json, get_json


st.title("User Management (Bank)")
st.caption("Create customer accounts (bank officers only).")

auth = st.session_state.get("auth")
if not auth or auth.get("role") != "officer":
    st.warning("Please login as a bank officer from the Login page.")
    st.stop()

countries = get_json("/countries") or []
country_names = [f"{c['name']} ({c['code']})" for c in countries]
country_code_by_name = {f"{c['name']} ({c['code']})": c["code"] for c in countries}

with st.form("create_user_form"):
    username = st.text_input("New customer username")
    password = st.text_input("Temporary password", type="password")
    home = st.selectbox("Home Country", options=country_names, index=0) if country_names else st.text_input("Home Country (code)", value="US")
    submitted = st.form_submit_button("Create Customer Account")

if submitted:
    if not username or not password:
        st.error("Username and password are required.")
    else:
        payload = {
            "username": username,
            "password": password,
            "home_country": country_code_by_name.get(home, "US") if countries else home,
        }
        result = post_json(f"/bank/create_user?officer_user_id={auth['user_id']}", payload)
        if result:
            st.success(f"Created customer account: {result['username']} (id={result['id']})")

st.markdown("---")
st.info("Default officer login (first run): username `bank_admin` / password `bank_admin_123`")


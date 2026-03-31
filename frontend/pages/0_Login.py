import streamlit as st

from frontend.utils_frontend import post_json


st.title("Login")
st.caption("Login as a customer or bank officer.")

if "auth" not in st.session_state:
    st.session_state["auth"] = None

with st.form("login_form"):
    username = st.text_input("Username", value="")
    password = st.text_input("Password", type="password", value="")
    submitted = st.form_submit_button("Login")

if submitted:
    result = post_json("/auth/login", {"username": username, "password": password})
    if result:
        st.session_state["auth"] = result
        st.success(f"Logged in as {result['username']} ({result['role']}). Use the sidebar to navigate.")

if st.session_state.get("auth"):
    st.info(f"Current session: {st.session_state['auth']['username']} ({st.session_state['auth']['role']})")
    if st.button("Logout"):
        st.session_state["auth"] = None
        st.rerun()


from typing import Any, Dict, List, Optional

import requests
import streamlit as st

from utils.logging_utils import log_event

BACKEND_URL = "http://127.0.0.1:8000"

# region agent log
import os
import sys

log_event(
    hypothesis_id="F_frontend_api",
    location="frontend/utils_frontend.py:module",
    message="utils_frontend imported",
    data={"cwd": os.getcwd(), "sys_executable": sys.executable},
)
# endregion


def get_backend_url() -> str:
    session_url = st.session_state.get("backend_url") if hasattr(st, "session_state") else None
    if session_url:
        return session_url
    env_url = os.environ.get("BACKEND_URL")
    if env_url:
        return env_url
    try:
        # Streamlit will raise if no secrets.toml exists; handle that gracefully.
        if hasattr(st, "secrets"):
            return st.secrets.get("BACKEND_URL", BACKEND_URL)
    except Exception as exc:
        # region agent log
        log_event(
            hypothesis_id="F_frontend_api",
            location="frontend/utils_frontend.py:get_backend_url",
            message="Secrets not available; using default BACKEND_URL",
            data={"error": str(exc), "default": BACKEND_URL},
        )
        # endregion
    return BACKEND_URL


def post_json(path: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    url = f"{get_backend_url().rstrip('/')}{path}"
    # region agent log
    log_event(
        hypothesis_id="F_frontend_api",
        location="frontend/utils_frontend.py:post_json",
        message="POST request start",
        data={"url": url, "payload_keys": list(payload.keys())},
    )
    # endregion
    try:
        resp = requests.post(url, json=payload, timeout=60)
        resp.raise_for_status()
        # region agent log
        log_event(
            hypothesis_id="F_frontend_api",
            location="frontend/utils_frontend.py:post_json",
            message="POST request success",
            data={"url": url, "status_code": resp.status_code},
        )
        # endregion
        return resp.json()
    except Exception as exc:
        # region agent log
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        log_event(
            hypothesis_id="F_frontend_api",
            location="frontend/utils_frontend.py:post_json",
            message="POST request failed",
            data={"url": url, "error": str(exc), "status_code": status_code},
        )
        # endregion
        st.error(f"Failed to call backend: {exc}")
        return None


def get_json(path: str, params: Optional[Dict[str, Any]] = None) -> Optional[List[Dict[str, Any]]]:
    url = f"{get_backend_url().rstrip('/')}{path}"
    # region agent log
    log_event(
        hypothesis_id="F_frontend_api",
        location="frontend/utils_frontend.py:get_json",
        message="GET request start",
        data={"url": url, "params": params or {}},
    )
    # endregion
    try:
        resp = requests.get(url, params=params or {}, timeout=30)
        resp.raise_for_status()
        # region agent log
        log_event(
            hypothesis_id="F_frontend_api",
            location="frontend/utils_frontend.py:get_json",
            message="GET request success",
            data={"url": url, "status_code": resp.status_code},
        )
        # endregion
        return resp.json()
    except Exception as exc:
        # region agent log
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        log_event(
            hypothesis_id="F_frontend_api",
            location="frontend/utils_frontend.py:get_json",
            message="GET request failed",
            data={"url": url, "error": str(exc), "status_code": status_code},
        )
        # endregion
        st.error(f"Failed to fetch data from backend: {exc}")
        return None


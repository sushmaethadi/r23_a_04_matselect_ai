import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
except Exception:
    pass


def get_secret(name, default=None):
    """Read configuration from environment variables or optional Streamlit secrets."""
    env_value = os.getenv(name)
    if env_value:
        return env_value

    try:
        import streamlit as st  # Optional: only present when running Streamlit UI
        value = st.secrets.get(name, None)
        if value:
            return value
    except Exception:
        pass

    return default

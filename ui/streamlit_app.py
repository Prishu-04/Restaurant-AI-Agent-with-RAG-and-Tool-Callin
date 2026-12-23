"""Demo-only landing page; chat is intentionally disabled in Phase 1."""

import os

import streamlit as st

from ui.api_client import ApiClient

st.set_page_config(page_title="Restaurant AI Agent", page_icon="🍽️")
st.title("Restaurant AI Agent with RAG and Tool Calling")
st.warning(
    "Research/demo prototype using synthetic data only. Do not enter real personal, payment, "
    "or sensitive allergy information. This is not guaranteed allergen or medical advice."
)

api_base_url = os.getenv("API_BASE_URL", "http://localhost:8000")
health = ApiClient(api_base_url).readiness()
if health.reachable and health.status == "ready":
    st.success("API connectivity: ready")
elif health.reachable:
    st.warning("API connectivity: API is reachable, but its database is not ready")
else:
    st.error("API connectivity: unavailable")

st.subheader("Chat")
st.text_input("Message", disabled=True, placeholder="Chat will be available in a later phase")
st.button("Send", disabled=True)
st.caption("Chat, retrieval, and business operations are not enabled in this foundation phase.")

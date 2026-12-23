"""Streamlit client for the versioned HTTP API; no backend imports are permitted."""

import os

import streamlit as st

from ui.api_client import ApiClient, ApiError


def _render_action_card(api: ApiClient, card: dict[str, object]) -> None:
    action_type = str(card["action"])
    st.info("Reservation proposal awaiting your decision")
    if action_type == "create_reservation" and isinstance(card.get("reservation"), dict):
        details = card["reservation"]
        st.markdown(
            f"**Action:** Create reservation\n\n"
            f"**Date:** {details['date']}  \n"
            f"**Local time:** {details['local_time']} ({details['timezone']})  \n"
            f"**Party size:** {details['party_size']}  \n"
            f"**Expires:** {card['expires_at']}"
        )
    elif action_type == "cancel_reservation" and isinstance(card.get("reservation"), dict):
        details = card["reservation"]
        st.markdown(
            f"**Action:** Cancel reservation **{card.get('reservation_code', 'unknown')}**\n\n"
            f"**Scheduled date:** {details['date']}  \n"
            f"**Local time:** {details['local_time']} ({details['timezone']})  \n"
            f"**Party size:** {details['party_size']}  \n"
            f"**Expires:** {card['expires_at']}"
        )
    confirm_col, reject_col = st.columns(2)
    if confirm_col.button("Confirm this exact action", key=f"confirm-{card['id']}", type="primary"):
        try:
            confirmed = api.confirm(str(card["id"]))
            if confirmed.get("reservation_code"):
                st.success(f"Confirmed. Reservation reference: {confirmed['reservation_code']}")
            else:
                st.success(f"Action completed: {confirmed['status']}")
            st.rerun()
        except ApiError as error:
            st.error(f"Confirmation failed: {error} ({error.code}).")
    if reject_col.button("Reject", key=f"reject-{card['id']}"):
        try:
            api.reject(str(card["id"]))
            st.success("Proposal rejected. No reservation change was made.")
            st.rerun()
        except ApiError as error:
            st.error(f"Rejection failed: {error} ({error.code}).")


st.set_page_config(page_title="Restaurant AI Agent", page_icon="🍽️", layout="wide")
st.title("Restaurant AI Agent")
st.warning(
    "Synthetic public demo. Do not enter real personal, payment, or sensitive allergy information. "
    "Food allergy information is not medical advice."
)

api_base_url = str(
    st.secrets.get("API_BASE_URL", os.getenv("API_BASE_URL", "http://localhost:8000"))
)
token = str(st.secrets.get("DEMO_API_TOKEN", os.getenv("DEMO_API_TOKEN", "")))
if not token:
    st.error("Demo access is not configured. Set DEMO_API_TOKEN for the UI service.")
    st.stop()

if "demo_session_id" not in st.session_state:
    st.session_state.demo_session_id = str(
        st.secrets.get("DEMO_SESSION_ID", os.getenv("DEMO_SESSION_ID", ""))
    )

with st.sidebar:
    st.header("Demo access")
    st.caption("The API validates this session with your demo access token.")
    session_id = st.text_input("Synthetic session ID", key="demo_session_id")
    st.caption("Sample customer session: Demo Guest A")

health = ApiClient(api_base_url).readiness()
if health.reachable and health.status == "ready":
    st.success("API and database are ready")
elif health.reachable:
    st.warning("API is reachable, but the database is not ready")
else:
    st.error("API is unavailable")

if not session_id.strip():
    st.info("Enter the synthetic session ID supplied by the demo operator to begin.")
    st.stop()

client = ApiClient(api_base_url, token=token, session_id=session_id.strip())

try:
    history_payload = client.history()
    messages = history_payload.get("messages", [])
except ApiError as error:
    st.error(f"Could not load this demo session: {error} ({error.code}).")
    st.stop()

st.subheader("Conversation")
for message in messages:
    with st.chat_message(str(message["role"])):
        st.markdown(str(message["message"]))
        citations = message.get("citations") or []
        if citations:
            with st.expander("Sources"):
                for citation in citations:
                    source = str(citation.get("source_name", "Verified source"))
                    section = citation.get("section")
                    page = citation.get("page_number")
                    location = ", ".join(
                        item
                        for item in (
                            f"section: {section}" if section else "",
                            f"page: {page}" if page else "",
                        )
                        if item
                    )
                    st.markdown(f"**{source}**" + (f" — {location}" if location else ""))
        if message.get("pending_action_id"):
            try:
                action_payload = client.action(str(message["pending_action_id"]))
                card = action_payload["action"]
                if card["status"] == "proposed":
                    _render_action_card(client, card)
            except ApiError as error:
                st.error(f"Action status unavailable: {error} ({error.code}).")

with st.form("chat_form", clear_on_submit=True):
    user_message = st.text_area(
        "Ask in English or Hindi",
        placeholder="Ask about the menu, an order, or a reservation…",
        max_chars=4000,
        height=90,
    )
    sent = st.form_submit_button("Send", type="primary", disabled=not bool(user_message.strip()))
if sent and user_message.strip():
    try:
        result = client.chat(user_message.strip())
        if result.get("pending_action"):
            st.session_state.last_pending_action_id = result["pending_action"]["id"]
        if result.get("handoff_state"):
            st.session_state.last_handoff_id = result["handoff_state"]["ticket_reference"]
        st.rerun()
    except ApiError as error:
        st.error(f"The request could not be completed: {error} ({error.code}).")

st.subheader("Human handoff")
with st.form("handoff_form"):
    handoff_reason = st.selectbox(
        "Reason",
        ["customer_request", "service_issue", "allergy_question", "other"],
        format_func=lambda value: value.replace("_", " ").title(),
    )
    handoff_summary = st.text_area("Brief summary", max_chars=500, height=70)
    request_handoff = st.form_submit_button(
        "Request human help", disabled=len(handoff_summary.strip()) < 3
    )
if request_handoff:
    try:
        ticket = client.handoff(handoff_reason, handoff_summary.strip())
        st.session_state.last_handoff_id = ticket["ticket_reference"]
        st.success(f"Handoff ticket {ticket['ticket_reference']} is {ticket['status']}.")
    except ApiError as error:
        st.error(f"Handoff request failed: {error} ({error.code}).")

ticket_id = st.session_state.get("last_handoff_id")
if ticket_id:
    try:
        ticket = client.handoff_status(str(ticket_id))
        st.info(f"Handoff status: {ticket['status']} — reference {ticket['ticket_reference']}")
    except ApiError as error:
        st.error(f"Handoff status unavailable: {error} ({error.code}).")

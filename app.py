"""Geny Support Desk — Streamlit Prototype Entrypoint.

A clean, persistent-memory customer support agent prototype using mock data
and a modular Python service layer (`src/agent_service.py`) designed for
drop-in replacement with Hindsight + an LLM backend.
"""

from __future__ import annotations

import streamlit as st

from src.agent_service import SupportAgentService
from src.ui.chat_view import render_chat_interface
from src.ui.escalation_panel import render_escalation_panel
from src.ui.memory_panel import render_memory_panel
from src.ui.sidebar import render_sidebar
from src.ui.styles import inject_styles
from src.ui.ticket_dashboard import render_escalations_queue, render_ticket_dashboard


def _init_session_state() -> SupportAgentService:
    """Initialize persistent session state on first load."""
    if "agent_service" not in st.session_state:
        st.session_state["agent_service"] = SupportAgentService()
    service: SupportAgentService = st.session_state["agent_service"]

    if "selected_customer_id" not in st.session_state:
        st.session_state["selected_customer_id"] = "cust_maya"
    if "memory_enabled" not in st.session_state:
        st.session_state["memory_enabled"] = True
    if "simulate_error" not in st.session_state:
        st.session_state["simulate_error"] = False
    if "last_turn_result" not in st.session_state:
        st.session_state["last_turn_result"] = None
    if "active_error" not in st.session_state:
        st.session_state["active_error"] = None
    if "active_conversation_id" not in st.session_state:
        convs = service.get_customer_conversations(st.session_state["selected_customer_id"])
        st.session_state["active_conversation_id"] = convs[0].id if convs else None

    return service


def main() -> None:
    st.set_page_config(
        page_title="Geny Support Desk · Persistent-Memory AI Agent",
        page_icon="💬",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()

    service = _init_session_state()
    customer, active_conv_id = render_sidebar(service)
    conversation = service.get_conversation(active_conv_id)
    active_issue = service.get_ticket(conversation.issue_id)
    memory_enabled: bool = st.session_state["memory_enabled"]

    # Top Workspace Header
    header_l, header_r = st.columns([3.2, 1.4])
    with header_l:
        st.markdown(
            """
            <h2 style="margin:0 0 0.15rem 0;color:#0F172A;letter-spacing:-0.02em;">
                Support Workspace
            </h2>
            <p style="margin:0;color:#64748B;font-size:0.9rem;">
                Demonstrating persistent customer & issue memory across returning support sessions.
            </p>
            """,
            unsafe_allow_html=True,
        )
    with header_r:
        open_cnt = len(service.list_tickets(status="Open"))
        esc_cnt = len(service.list_tickets(status="Escalated"))
        st.markdown(
            f"""
            <div style="text-align:right;padding-top:0.35rem;">
                <span class="badge badge-open">{open_cnt} Open</span>
                <span class="badge badge-escalated">{esc_cnt} Escalated</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

    # Main Navigation Tabs
    tab_chat, tab_tickets, tab_escalations = st.tabs(
        [
            "Support Chat & Memory",
            f"Ticket Dashboard ({len(service.list_tickets())})",
            f"Human Escalations ({len(service.list_handoffs())})",
        ]
    )

    with tab_chat:
        chat_col, inspector_col = st.columns([1.45, 1.05], gap="large")
        with chat_col:
            render_chat_interface(
                service=service,
                customer=customer,
                conversation=conversation,
                active_issue=active_issue,
                memory_enabled=memory_enabled,
            )

        with inspector_col:
            render_memory_panel(
                service=service,
                customer=customer,
                conversation=conversation,
                active_issue=active_issue,
                last_turn=st.session_state.get("last_turn_result"),
                memory_enabled=memory_enabled,
            )
            st.divider()
            render_escalation_panel(
                service=service,
                customer=customer,
                conversation=conversation,
                active_issue=active_issue,
            )

    with tab_tickets:
        render_ticket_dashboard(service)

    with tab_escalations:
        render_escalations_queue(service)


if __name__ == "__main__":
    main()


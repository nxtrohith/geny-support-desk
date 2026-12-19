"""ShopEase Help Center — Streamlit Split-Screen Persistent-Memory Prototype.

A shopper-friendly e-commerce customer support demo showing live AI memory
workflow alongside the chat. All UI calls go through `SupportAgentService`
(`src/agent_service.py`) so the mock backend can be swapped for a real
Hindsight + LLM backend later.
"""

from __future__ import annotations

import html
import streamlit as st

from src.agent_service import SupportAgentService
from src.ui.chat_view import render_chat_interface
from src.ui.escalation_panel import render_escalation_panel
from src.ui.memory_panel import render_memory_panel
from src.ui.sidebar import render_sidebar
from src.ui.styles import inject_styles
from src.ui.ticket_dashboard import render_my_orders


def _init_session_state() -> SupportAgentService:
    if "agent_service" not in st.session_state:
        st.session_state["agent_service"] = SupportAgentService()
    service: SupportAgentService = st.session_state["agent_service"]

    if "selected_customer_id" not in st.session_state:
        st.session_state["selected_customer_id"] = None
    if "memory_enabled" not in st.session_state:
        st.session_state["memory_enabled"] = True
    if "simulate_error" not in st.session_state:
        st.session_state["simulate_error"] = False
    if "last_turn_result" not in st.session_state:
        st.session_state["last_turn_result"] = None
    if "active_error" not in st.session_state:
        st.session_state["active_error"] = None
    if "active_conversation_id" not in st.session_state:
        st.session_state["active_conversation_id"] = None

    return service


def main() -> None:
    st.set_page_config(
        page_title="ShopEase Help Center · Customer Support",
        page_icon="🛍️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()

    service = _init_session_state()
    customer, active_conv_id = render_sidebar(service)
    memory_enabled: bool = st.session_state["memory_enabled"]

    if customer is None or active_conv_id is None:
        st.markdown(
            """
            <div style="padding:2rem 0 1rem 0;">
                <h2 style="margin:0 0 0.35rem 0;color:#0F172A;letter-spacing:-0.02em;">
                    Welcome to ShopEase Help Center
                </h2>
                <p style="margin:0;color:#64748B;font-size:0.95rem;max-width:600px;">
                    This app starts completely blank — zero pre-seeded customers, orders, or memories.
                    Create a customer in the <strong>+ New Customer</strong> form in the sidebar to begin
                    storing and recalling real memories in Hindsight Cloud.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        status = service.backend_status
        hs_dot = "🟢" if status["hindsight_live"] else "⚪"
        llm_dot = "🟢" if status["llm_live"] else "⚪"
        st.info(
            f"{hs_dot} **Memory:** {status['hindsight_label']}  ·  "
            f"{llm_dot} **LLM:** {status['llm_label']}",
        )
        return

    conversation = service.get_conversation(active_conv_id)
    active_issue = service.get_ticket(conversation.issue_id)

    first_name = customer.display_name.split()[0]
    my_order_count = len(service.list_tickets(customer_id=customer.id))

    # Friendly shopper header
    header_l, header_r = st.columns([3.2, 1.4])
    with header_l:
        st.markdown(
            f"""
            <h2 style="margin:0 0 0.15rem 0;color:#0F172A;letter-spacing:-0.02em;">
                Hi {html.escape(first_name)}, how can we help?
            </h2>
            <p style="margin:0;color:#64748B;font-size:0.9rem;">
                Product support, returns, replacements & refunds — without repeating yourself.
            </p>
            """,
            unsafe_allow_html=True,
        )
    with header_r:
        pill = (
            '<span class="badge badge-memory-on">Smart Memory ON</span>'
            if memory_enabled
            else '<span class="badge badge-memory-off">Stateless Mode (OFF)</span>'
        )
        st.markdown(
            f'<div style="text-align:right;padding-top:0.45rem;">{pill}</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)

    # Two clean shopper-facing tabs
    tab_chat, tab_orders = st.tabs(
        [
            "Help Chat",
            f"My Orders & Requests ({my_order_count})",
        ]
    )

    with tab_chat:
        chat_col, workflow_col = st.columns([1.45, 1.05], gap="large")
        with chat_col:
            render_chat_interface(
                service=service,
                customer=customer,
                conversation=conversation,
                active_issue=active_issue,
                memory_enabled=memory_enabled,
            )

        with workflow_col:
            render_memory_panel(
                service=service,
                customer=customer,
                conversation=conversation,
                active_issue=active_issue,
                last_turn=st.session_state.get("last_turn_result"),
                memory_enabled=memory_enabled,
            )
            render_escalation_panel(
                service=service,
                customer=customer,
                conversation=conversation,
                active_issue=active_issue,
            )

    with tab_orders:
        render_my_orders(service, customer)


if __name__ == "__main__":
    main()

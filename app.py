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
from src.ui.styles import hero_html, inject_styles, onboarding_html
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


def _render_kpis(service: SupportAgentService, customer_id: str) -> None:
    """Four at-a-glance numbers that make the memory effect visible."""
    memories = service.get_customer_memories(customer_id, include_superseded=False)
    tickets = service.list_tickets(customer_id=customer_id)
    failed = sum(1 for t in tickets for s in t.resolutions if s.outcome == "Failed")
    last_turn = st.session_state.get("last_turn_result")
    latency = f"{last_turn.latency_ms} ms" if last_turn is not None else "—"

    cols = st.columns(4)
    with cols[0]:
        st.metric("Saved memories", len(memories), border=True, help="Durable facts stored for this shopper.")
    with cols[1]:
        st.metric("Failed fixes remembered", failed, border=True, help="Steps the agent will not suggest again.")
    with cols[2]:
        st.metric("Orders & requests", len(tickets), border=True)
    with cols[3]:
        st.metric("Last reply time", latency, border=True)


def main() -> None:
    st.set_page_config(
        page_title="ShopEase Help Center · Customer Support",
        page_icon=":material/shopping_bag:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()

    service = _init_session_state()
    customer, active_conv_id = render_sidebar(service)
    memory_enabled: bool = st.session_state["memory_enabled"]

    st.html(hero_html(service.backend_status, memory_enabled))

    if customer is None or active_conv_id is None:
        st.html(
            """
            <div class="panel-title" style="font-size:1.25rem;">Welcome. Let's see support that remembers.</div>
            <div class="panel-sub">
                This demo starts blank: no pre-seeded customers, orders or memories.
                Everything you create is stored and recalled through Hindsight.
            </div>
            """
        )
        st.html(onboarding_html())
        st.html(
            """
            <div class="cta-card">
                <strong>Get started:</strong> open <strong>New customer</strong> in the left sidebar,
                fill in a name and product, and press <strong>Create customer</strong>.
            </div>
            """
        )
        return

    conversation = service.get_conversation(active_conv_id)
    active_issue = service.get_ticket(conversation.issue_id)

    first_name = customer.display_name.split()[0]
    my_order_count = len(service.list_tickets(customer_id=customer.id))

    # Greeting + context chips
    order_chip = ""
    if active_issue:
        order_ref = active_issue.order_id or active_issue.id
        order_chip = f'<span class="ctx-chip">Order {html.escape(order_ref)}</span>'
    st.html(
        f"""
        <div class="greet-row">
            <div class="greeting">Hi {html.escape(first_name)}, how can we help?</div>
            <div class="ctx-row">
                <span class="ctx-chip">{html.escape(customer.product_version)}</span>
                {order_chip}
                <span class="ctx-chip">{html.escape(customer.operating_environment)}</span>
            </div>
        </div>
        """
    )
    _render_kpis(service, customer.id)

    # View switcher (segmented control so buttons elsewhere can change it)
    pending_view = st.session_state.pop("_pending_view", None)
    if pending_view:
        st.session_state["main_view"] = pending_view
    view_labels = {"chat": "Help chat", "orders": f"My orders & requests ({my_order_count})"}
    view = st.segmented_control(
        "View",
        options=list(view_labels),
        format_func=lambda v: view_labels[v],
        default="chat",
        key="main_view",
        label_visibility="collapsed",
        width="content",
    )

    if view == "orders":
        render_my_orders(service, customer)
        return

    chat_col, workflow_col = st.columns([1.35, 1.0], gap="large")
    with chat_col:
        render_chat_interface(
            service=service,
            customer=customer,
            conversation=conversation,
            active_issue=active_issue,
            memory_enabled=memory_enabled,
        )

    with workflow_col:
        with st.container(height=700, border=False, key="workflow_panel"):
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


if __name__ == "__main__":
    main()

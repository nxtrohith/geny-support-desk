"""Sidebar component: Shopper switcher, Memory Mode toggle, past chats, demo reset."""

from __future__ import annotations

from typing import Optional
import html
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.models import Customer


def render_sidebar(service: SupportAgentService) -> tuple[Optional[Customer], Optional[str]]:
    """Render sidebar controls and return (customer, active_conversation_id) or (None, None)."""
    if st.session_state.pop("_pending_reset", False):
        service.reset_demo_data()
        st.session_state["selected_customer_id"] = None
        st.session_state.pop("customer_selector_widget", None)
        st.session_state["active_conversation_id"] = None
        st.session_state["last_turn_result"] = None
        st.session_state["memory_enabled"] = True
        st.session_state["memory_toggle_widget"] = True
        st.session_state["simulate_error"] = False
        st.session_state["simulate_error_widget"] = False
        st.session_state["active_error"] = None
        st.toast("Session cleared — starting completely fresh!", icon="🔄")

    pending_cust = st.session_state.pop("_pending_customer_id", None)
    if pending_cust:
        st.session_state["selected_customer_id"] = pending_cust
        st.session_state["customer_selector_widget"] = pending_cust
        pending_conv = st.session_state.pop("_pending_conversation_id", None)
        if pending_conv:
            st.session_state["active_conversation_id"] = pending_conv
        st.session_state["last_turn_result"] = None

    with st.sidebar:
        st.markdown(
            """
            <div class="brand-box">
                <div class="brand-title">Shop<span class="brand-accent">Ease</span> Help</div>
                <div class="brand-subtitle">Customer Care · Hindsight Live</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 1. Customer Profile Switcher + New Customer Form
        st.markdown('<div class="section-kicker">Customers</div>', unsafe_allow_html=True)
        customers = service.list_customers()
        customer: Optional[Customer] = None
        active_conv_id: Optional[str] = None

        if customers:
            customer_ids = [c.id for c in customers]
            customer_labels = {
                c.id: f"{c.display_name} · {c.product_version}" for c in customers
            }

            current_cust_id = st.session_state.get("selected_customer_id")
            if current_cust_id not in customer_ids:
                current_cust_id = customer_ids[0]
                st.session_state["selected_customer_id"] = current_cust_id

            selected_cust_id = st.selectbox(
                "Switch customer",
                options=customer_ids,
                index=customer_ids.index(current_cust_id),
                format_func=lambda cid: customer_labels[cid],
                label_visibility="collapsed",
                key="customer_selector_widget",
            )

            if selected_cust_id != st.session_state.get("selected_customer_id"):
                st.session_state["selected_customer_id"] = selected_cust_id
                convs = service.get_customer_conversations(selected_cust_id)
                st.session_state["active_conversation_id"] = convs[0].id if convs else None
                st.session_state["last_turn_result"] = None

            customer = service.get_customer(selected_cust_id)

            st.markdown(
                f"""
                <div class="profile-card">
                    <div class="profile-header">
                        <div class="avatar-circle">{html.escape(customer.avatar_initials)}</div>
                        <div>
                            <div style="font-weight:700;color:#0F172A;font-size:0.92rem;">{html.escape(customer.display_name)}</div>
                            <div style="color:#2563EB;font-size:0.75rem;font-weight:600;">{html.escape(customer.email)}</div>
                        </div>
                    </div>
                    <div class="profile-meta-row"><span class="profile-meta-label">Product:</span> {html.escape(customer.product_version)}</div>
                    <div class="profile-meta-row"><span class="profile-meta-label">Context:</span> {html.escape(customer.operating_environment)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.caption("No customers yet. Add one to start chatting.")

        with st.expander("+ New Customer", expanded=not customers):
            with st.form("sidebar_new_customer_form", clear_on_submit=True):
                new_name = st.text_input("Name *", placeholder="e.g., Alex Morgan")
                new_email = st.text_input("Email", placeholder="alex@example.com")
                new_product = st.text_input("Product / Topic", placeholder="e.g., Wireless Earbuds")
                new_order = st.text_input("Order ID (optional)", placeholder="e.g., ORD-1001")
                new_ctx = st.text_input("City / Device (optional)", placeholder="e.g., Austin, iPhone 16")
                if st.form_submit_button("Create Customer", use_container_width=True, type="primary"):
                    try:
                        created, conv = service.create_customer(
                            display_name=new_name,
                            email=new_email,
                            product_name=new_product,
                            order_id=new_order,
                            shipping_context=new_ctx,
                        )
                        st.session_state["selected_customer_id"] = created.id
                        st.session_state["customer_selector_widget"] = created.id
                        st.session_state["active_conversation_id"] = conv.id
                        st.session_state["last_turn_result"] = None
                        st.toast(f"Created {created.display_name}!", icon="✅")
                        st.rerun()
                    except AgentServiceError as exc:
                        st.error(str(exc))

        # 2. Memory ON/OFF Toggle
        st.markdown('<div class="section-kicker">Compare AI Memory</div>', unsafe_allow_html=True)
        memory_enabled = st.toggle(
            "Remember my history",
            value=st.session_state.get("memory_enabled", True),
            help="Turn OFF to see how a regular chatbot forgets your order and repeats failed steps.",
            key="memory_toggle_widget",
        )
        st.session_state["memory_enabled"] = memory_enabled

        if memory_enabled:
            st.markdown(
                '<span class="badge badge-memory-on">Memory ON · Remembers you</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="badge badge-memory-off">Memory OFF · Starts from scratch</span>',
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

        # 3. Chats (when a customer is selected)
        if customer is not None:
            st.markdown('<div class="section-kicker">Your Chats</div>', unsafe_allow_html=True)
            if st.button("+ New Chat", use_container_width=True, type="primary"):
                new_conv = service.start_new_conversation(customer.id)
                st.session_state["active_conversation_id"] = new_conv.id
                st.session_state["last_turn_result"] = None
                st.toast(f"Started {new_conv.title}", icon="💬")
                st.rerun()

            conversations = service.get_customer_conversations(customer.id)
            if not conversations:
                new_conv = service.start_new_conversation(customer.id)
                conversations = [new_conv]

            active_conv_id = st.session_state.get("active_conversation_id")
            if active_conv_id not in [c.id for c in conversations]:
                active_conv_id = conversations[0].id
                st.session_state["active_conversation_id"] = active_conv_id

            for conv in conversations:
                is_selected = conv.id == active_conv_id
                dot = {"Active": "🟢", "Closed": "⚪", "Escalated": "🔵"}.get(conv.status, "⚪")
                msg_count = len(conv.messages)
                btn_label = f"{dot} {conv.title}\n{msg_count} message{'s' if msg_count != 1 else ''}"
                if st.button(
                    btn_label,
                    key=f"select_conv_{conv.id}",
                    use_container_width=True,
                    type="secondary" if not is_selected else "primary",
                ):
                    if conv.id != active_conv_id:
                        st.session_state["active_conversation_id"] = conv.id
                        st.session_state["last_turn_result"] = None
                        st.rerun()

        st.divider()

        # 4. Session Controls & Testing
        st.markdown('<div class="section-kicker">Controls</div>', unsafe_allow_html=True)
        if st.button("Clear Session Data", use_container_width=True):
            st.session_state["_pending_reset"] = True
            st.rerun()

        with st.expander("Testing Options", expanded=False):
            sim_err = st.checkbox(
                "Simulate Error",
                value=st.session_state.get("simulate_error", False),
                key="simulate_error_widget",
                help="Simulates a temporary connection issue on the next message.",
            )
            st.session_state["simulate_error"] = sim_err
            status = service.backend_status
            hs_dot = "🟢" if status["hindsight_live"] else "⚪"
            llm_dot = "🟢" if status["llm_live"] else "⚪"
            st.caption(f"{hs_dot} Memory: {status['hindsight_label']}")
            st.caption(f"{llm_dot} LLM: {status['llm_label']}")
            if status["hindsight_error"]:
                st.caption(f"Last memory error: {status['hindsight_error'][:120]}")
            if status["llm_error"]:
                st.caption(f"Last LLM error: {status['llm_error'][:120]}")

    return customer, active_conv_id

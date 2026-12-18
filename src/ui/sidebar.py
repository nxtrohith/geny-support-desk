"""Sidebar component: Customer selector, memory toggle, conversation history, demo reset."""

from __future__ import annotations

import html
import streamlit as st

from src.agent_service import SupportAgentService
from src.models import Customer


def render_sidebar(service: SupportAgentService) -> tuple[Customer, str]:
    """Render sidebar controls and return (selected_customer, active_conversation_id)."""
    # Apply any deferred resets or programmatic customer switches BEFORE widgets instantiate
    if st.session_state.pop("_pending_reset", False):
        service.reset_demo_data()
        convs = service.get_customer_conversations("cust_maya")
        st.session_state["selected_customer_id"] = "cust_maya"
        st.session_state["customer_selector_widget"] = "cust_maya"
        st.session_state["active_conversation_id"] = convs[0].id if convs else None
        st.session_state["last_turn_result"] = None
        st.session_state["memory_enabled"] = True
        st.session_state["memory_toggle_widget"] = True
        st.session_state["simulate_error"] = False
        st.session_state["simulate_error_widget"] = False
        st.session_state["active_error"] = None
        st.toast("Demo data restored to initial seeded state.", icon="🔄")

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
                <div class="brand-title">Geny Support Desk</div>
                <div class="brand-subtitle">CloudVault Studio · Persistent-Memory AI Agent</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 1. Customer Profile Selector
        st.markdown('<div class="section-kicker">Customer Profile</div>', unsafe_allow_html=True)
        customers = service.list_customers()
        customer_ids = [c.id for c in customers]
        customer_labels = {c.id: f"{c.display_name} — {c.company}" for c in customers}

        current_cust_id = st.session_state.get("selected_customer_id", customer_ids[0])
        if current_cust_id not in customer_ids:
            current_cust_id = customer_ids[0]

        selected_cust_id = st.selectbox(
            "Select customer",
            options=customer_ids,
            index=customer_ids.index(current_cust_id),
            format_func=lambda cid: customer_labels[cid],
            label_visibility="collapsed",
            key="customer_selector_widget",
        )

        # Handle customer switch cleanly
        if selected_cust_id != st.session_state.get("selected_customer_id"):
            st.session_state["selected_customer_id"] = selected_cust_id
            convs = service.get_customer_conversations(selected_cust_id)
            st.session_state["active_conversation_id"] = convs[0].id if convs else None
            st.session_state["last_turn_result"] = None

        customer = service.get_customer(selected_cust_id)

        # Customer profile details card
        st.markdown(
            f"""
            <div class="profile-card">
                <div class="profile-header">
                    <div class="avatar-circle">{html.escape(customer.avatar_initials)}</div>
                    <div>
                        <div style="font-weight:700;color:#0F172A;font-size:0.9rem;">{html.escape(customer.display_name)}</div>
                        <div style="color:#64748B;font-size:0.76rem;">{html.escape(customer.plan)} · {html.escape(customer.company)}</div>
                    </div>
                </div>
                <div class="profile-meta-row"><span class="profile-meta-label">Product:</span> {html.escape(customer.product_version)}</div>
                <div class="profile-meta-row"><span class="profile-meta-label">OS / Env:</span> {html.escape(customer.operating_environment)}</div>
                <div class="profile-meta-row"><span class="profile-meta-label">Contact:</span> {html.escape(customer.email)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 2. Memory Enabled / Disabled Toggle (for A/B Demo Comparison)
        st.markdown('<div class="section-kicker">Hindsight Memory Mode</div>', unsafe_allow_html=True)
        memory_enabled = st.toggle(
            "Enable Hindsight Memory",
            value=st.session_state.get("memory_enabled", True),
            help=(
                "Toggle ON to retrieve & retain persistent customer/issue memories. "
                "Toggle OFF to compare against a stateless chatbot that starts from zero."
            ),
            key="memory_toggle_widget",
        )
        st.session_state["memory_enabled"] = memory_enabled

        if memory_enabled:
            st.markdown(
                '<span class="badge badge-memory-on">Memory ON · Recalling & Learning</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="badge badge-memory-off">Memory OFF · Stateless Baseline</span>',
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

        # 3. New Conversation Button & Previous Conversation History
        st.markdown('<div class="section-kicker">Conversations</div>', unsafe_allow_html=True)
        if st.button("+ New Conversation", use_container_width=True, type="primary"):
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

        st.caption(f"Previous & active sessions ({len(conversations)})")
        for conv in conversations:
            is_selected = conv.id == active_conv_id
            status_dot = {"Active": "🟢", "Closed": "⚪", "Escalated": "🔴"}.get(conv.status, "⚪")
            msg_count = len(conv.messages)
            btn_label = f"{status_dot} {conv.title}\n{conv.updated_at} · {msg_count} msg{'s' if msg_count != 1 else ''}"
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

        # 4. Demo Reset & Testing Controls
        st.markdown('<div class="section-kicker">Demo Controls</div>', unsafe_allow_html=True)
        if st.button("Reset Demo Data", use_container_width=True):
            st.session_state["_pending_reset"] = True
            st.rerun()

        with st.expander("Testing & Backend Options", expanded=False):
            sim_err = st.checkbox(
                "Simulate Backend Error",
                value=st.session_state.get("simulate_error", False),
                key="simulate_error_widget",
                help="Triggers a recoverable error on the next message to test error indicators.",
            )
            st.session_state["simulate_error"] = sim_err
            st.caption("Backend adapter: `SupportAgentService` (Mock Hindsight Mode)")

    return customer, active_conv_id


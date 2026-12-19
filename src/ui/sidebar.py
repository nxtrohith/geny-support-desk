"""Sidebar component: Shopper switcher, Memory Mode toggle, past chats, demo reset."""

from __future__ import annotations

from typing import Optional
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.models import Customer
from src.ui.styles import mode_card_html, profile_card_html, sidebar_kicker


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
        st.session_state["main_view"] = "chat"
        st.toast("Session cleared. Starting fresh.", icon=":material/refresh:")

    pending_cust = st.session_state.pop("_pending_customer_id", None)
    if pending_cust:
        st.session_state["selected_customer_id"] = pending_cust
        st.session_state["customer_selector_widget"] = pending_cust
        pending_conv = st.session_state.pop("_pending_conversation_id", None)
        if pending_conv:
            st.session_state["active_conversation_id"] = pending_conv
        st.session_state["last_turn_result"] = None

    with st.sidebar:
        st.html(
            """
            <div class="brand-box">
                <div class="brand-row">
                    <div class="brand-mark">🛍️</div>
                    <div>
                        <div class="brand-title">Shop<span class="brand-accent">Ease</span> Help</div>
                        <div class="brand-subtitle">Customer care · Hindsight memory</div>
                    </div>
                </div>
            </div>
            """
        )

        # 1. Customer switcher + new customer form
        st.html(sidebar_kicker("Customer"))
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

            st.html(
                profile_card_html(
                    customer.display_name,
                    customer.email,
                    customer.avatar_initials,
                    customer.product_version,
                    customer.operating_environment,
                )
            )
        else:
            st.caption("No customers yet. Create one below to start.")

        with st.expander("New customer", icon=":material/person_add:", expanded=not customers):
            with st.form("sidebar_new_customer_form", clear_on_submit=True):
                new_name = st.text_input("Name (required)", placeholder="e.g., Alex Morgan")
                new_email = st.text_input("Email", placeholder="alex@example.com")
                new_product = st.text_input("Product or topic", placeholder="e.g., Wireless Earbuds")
                new_order = st.text_input("Order ID (optional)", placeholder="e.g., ORD-1001")
                new_ctx = st.text_input("City / device (optional)", placeholder="e.g., Austin, iPhone 16")
                if st.form_submit_button(
                    "Create customer", icon=":material/add:", width="stretch", type="primary"
                ):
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
                        st.toast(f"Created {created.display_name}", icon=":material/check_circle:")
                        st.rerun()
                    except AgentServiceError as exc:
                        st.error(str(exc), icon=":material/error:")

        # 2. Memory ON/OFF toggle
        st.html(sidebar_kicker("Compare AI memory"))
        memory_enabled = st.toggle(
            "Remember my history",
            value=st.session_state.get("memory_enabled", True),
            help="Turn OFF to see how a regular chatbot forgets your order and repeats failed steps.",
            key="memory_toggle_widget",
        )
        st.session_state["memory_enabled"] = memory_enabled
        st.html(mode_card_html(memory_enabled))

        # 3. Chats (when a customer is selected)
        if customer is not None:
            st.html(sidebar_kicker("Your chats"))
            if st.button("New chat", icon=":material/add_comment:", width="stretch", type="primary"):
                new_conv = service.start_new_conversation(customer.id)
                st.session_state["active_conversation_id"] = new_conv.id
                st.session_state["last_turn_result"] = None
                st.session_state["_pending_view"] = "chat"
                st.toast(f"Started {new_conv.title}", icon=":material/chat:")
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
                icon = {
                    "Active": ":material/chat_bubble:",
                    "Closed": ":material/check_circle:",
                    "Escalated": ":material/support_agent:",
                }.get(conv.status, ":material/chat_bubble:")
                msg_count = len(conv.messages)
                btn_label = f"{conv.title} · {msg_count} msg{'s' if msg_count != 1 else ''}"
                if st.button(
                    btn_label,
                    key=f"select_conv_{conv.id}",
                    icon=icon,
                    width="stretch",
                    type="primary" if is_selected else "secondary",
                ):
                    if conv.id != active_conv_id:
                        st.session_state["active_conversation_id"] = conv.id
                        st.session_state["last_turn_result"] = None
                        st.session_state["_pending_view"] = "chat"
                        st.rerun()

        # 4. Session controls & testing
        st.html(sidebar_kicker("Session"))
        if st.button("Clear session data", icon=":material/restart_alt:", width="stretch"):
            st.session_state["_pending_reset"] = True
            st.rerun()

        with st.expander("Testing options", icon=":material/tune:", expanded=False):
            sim_err = st.checkbox(
                "Simulate error",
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

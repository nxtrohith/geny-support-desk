"""Shopper-facing 'My Orders & Requests' view (replaces admin Ticket Dashboard)."""

from __future__ import annotations

import html
import streamlit as st

from src.agent_service import SupportAgentService
from src.models import Customer
from src.ui.escalation_panel import render_handoff_card
from src.ui.styles import status_badge


def render_my_orders(service: SupportAgentService, customer: Customer) -> None:
    """Render clean order & support request cards for the active shopper only."""
    my_orders = service.list_tickets(customer_id=customer.id)

    st.markdown(
        f"""
        <div style="margin-bottom:0.75rem;">
            <h4 style="margin:0;color:#0F172A;">{html.escape(customer.display_name.split()[0])}'s Orders & Support Requests</h4>
            <p style="margin:0.15rem 0 0 0;color:#64748B;font-size:0.88rem;">
                View your recent orders, see what troubleshooting we've already tried, or jump right back into chat.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not my_orders:
        st.info("You don't have any active orders or support requests yet.")
        return

    for order in my_orders:
        order_ref = order.order_id or order.id
        item_name = order.item_name or customer.product_version
        failed_count = sum(1 for s in order.resolutions if s.outcome == "Failed")
        worked_count = sum(1 for s in order.resolutions if s.outcome == "Worked")

        with st.container(border=True):
            left, right = st.columns([3.3, 1.3])
            with left:
                meta_parts = [f"Order {html.escape(order_ref)}"]
                if order.purchase_date:
                    meta_parts.append(f"Purchased {html.escape(order.purchase_date)}")
                if order.order_total:
                    meta_parts.append(html.escape(order.order_total))

                st.markdown(
                    f"""
                    <div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;margin-bottom:0.25rem;">
                        <span style="font-weight:700;font-size:0.98rem;color:#0F172A;">{html.escape(item_name)}</span>
                        {status_badge(order.status)}
                    </div>
                    <div style="font-size:0.82rem;color:#475569;margin-bottom:0.25rem;">
                        {" · ".join(meta_parts)}
                    </div>
                    <div style="font-size:0.86rem;color:#0F172A;margin-bottom:0.25rem;">
                        <strong>Help request:</strong> {html.escape(order.summary)}
                    </div>
                    <div style="font-size:0.79rem;color:#64748B;">
                        {html.escape(order.return_window_status or order.product_area)}
                        · {failed_count} tried (didn't work) · {worked_count} worked
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with right:
                st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
                if st.button(
                    "Get Help in Chat",
                    key=f"order_chat_{order.id}",
                    use_container_width=True,
                    type="primary" if order.status != "Resolved" else "secondary",
                ):
                    convs = service.get_customer_conversations(customer.id)
                    matching = [c for c in convs if c.issue_id == order.id]
                    st.session_state["_pending_customer_id"] = customer.id
                    st.session_state["_pending_conversation_id"] = (
                        matching[0].id if matching else (convs[0].id if convs else None)
                    )
                    st.toast("Switch to the 'Help Chat' tab to continue.", icon="💬")
                    st.rerun()

            if order.resolutions:
                with st.expander(f"See what we've tried ({len(order.resolutions)})", expanded=False):
                    for step in order.resolutions:
                        icon = {"Failed": "❌", "Worked": "✅", "Pending": "⏳"}.get(step.outcome, "•")
                        label = {"Failed": "Didn't work", "Worked": "Worked", "Pending": "Trying next"}.get(step.outcome, step.outcome)
                        st.markdown(f"- {icon} **{step.action}** — *{label}*")

            handoff = service.get_handoff_for_issue(order.id)
            if handoff:
                with st.expander("View specialist handoff summary", expanded=False):
                    render_handoff_card(handoff, key_prefix=f"ord_{order.id}")


# Keep legacy alias imports harmless if referenced externally
def render_ticket_dashboard(service: SupportAgentService) -> None:
    cust_id = st.session_state.get("selected_customer_id")
    if not cust_id:
        st.info("Create a customer first to view orders.")
        return
    render_my_orders(service, service.get_customer(cust_id))


def render_escalations_queue(service: SupportAgentService) -> None:
    cust_id = st.session_state.get("selected_customer_id")
    if not cust_id:
        st.info("No active specialist requests right now.")
        return
    handoffs = service.list_handoffs(customer_id=cust_id)
    if not handoffs:
        st.info("No active specialist requests right now.")
        return
    for handoff in handoffs:
        render_handoff_card(handoff, key_prefix="queue")

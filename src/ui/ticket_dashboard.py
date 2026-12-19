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
    first = customer.display_name.split()[0]

    st.html(
        f"""
        <div class="panel-title">{html.escape(first)}'s orders and support requests</div>
        <div class="panel-sub">Review recent orders, see what troubleshooting is already done, or jump back into chat.</div>
        """
    )

    if not my_orders:
        st.info(
            "Create an order for this customer by describing a problem in Help chat.",
            title="No orders or requests yet",
            icon=":material/inbox:",
        )
        return

    for order in my_orders:
        order_ref = order.order_id or order.id
        item_name = order.item_name or customer.product_version
        failed_count = sum(1 for s in order.resolutions if s.outcome == "Failed")
        worked_count = sum(1 for s in order.resolutions if s.outcome == "Worked")

        with st.container(border=True):
            left, right = st.columns([3.3, 1.3], vertical_alignment="center")
            with left:
                meta_parts = [f"Order {html.escape(order_ref)}"]
                if order.purchase_date:
                    meta_parts.append(f"Purchased {html.escape(order.purchase_date)}")
                if order.order_total:
                    meta_parts.append(html.escape(order.order_total))

                st.html(
                    f"""
                    <div class="order-head">
                        <span class="order-title">{html.escape(item_name)}</span>
                        {status_badge(order.status)}
                    </div>
                    <div class="order-meta">{" · ".join(meta_parts)}</div>
                    <div class="order-summary"><strong>Help request:</strong> {html.escape(order.summary)}</div>
                    <div class="order-foot">
                        {html.escape(order.return_window_status or order.product_area)}
                        · {failed_count} tried (didn't work) · {worked_count} worked
                    </div>
                    """
                )

            with right:
                if st.button(
                    "Get help in chat",
                    key=f"order_chat_{order.id}",
                    icon=":material/chat:",
                    width="stretch",
                    type="primary" if order.status != "Resolved" else "secondary",
                ):
                    convs = service.get_customer_conversations(customer.id)
                    matching = [c for c in convs if c.issue_id == order.id]
                    st.session_state["_pending_customer_id"] = customer.id
                    st.session_state["_pending_conversation_id"] = (
                        matching[0].id if matching else (convs[0].id if convs else None)
                    )
                    st.session_state["_pending_view"] = "chat"
                    st.rerun()

            if order.resolutions:
                with st.expander(
                    f"See what we've tried ({len(order.resolutions)})",
                    icon=":material/checklist:",
                    expanded=False,
                ):
                    for step in order.resolutions:
                        icon = {"Failed": ":material/cancel:", "Worked": ":material/check_circle:", "Pending": ":material/schedule:"}.get(
                            step.outcome, ":material/circle:"
                        )
                        label = {"Failed": "Didn't work", "Worked": "Worked", "Pending": "Trying next"}.get(step.outcome, step.outcome)
                        st.markdown(f"{icon} **{step.action}** — *{label}*")

            handoff = service.get_handoff_for_issue(order.id)
            if handoff:
                with st.expander(
                    "View specialist handoff summary",
                    icon=":material/support_agent:",
                    expanded=False,
                ):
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

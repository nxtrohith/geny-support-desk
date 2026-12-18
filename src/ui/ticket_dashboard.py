"""Support Ticket Dashboard component (Open, Resolved, Escalated)."""

from __future__ import annotations

import html
import streamlit as st

from src.agent_service import SupportAgentService
from src.models import TicketStatus
from src.ui.escalation_panel import render_handoff_card
from src.ui.styles import severity_badge, status_badge


def render_ticket_dashboard(service: SupportAgentService) -> None:
    """Render the full support ticket dashboard with status filtering and quick actions."""
    all_tickets = service.list_tickets()
    open_count = sum(1 for t in all_tickets if t.status == "Open")
    resolved_count = sum(1 for t in all_tickets if t.status == "Resolved")
    escalated_count = sum(1 for t in all_tickets if t.status == "Escalated")

    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    kpis = [
        (k1, "Total Tickets", len(all_tickets), "#0F172A"),
        (k2, "Open", open_count, "#1D4ED8"),
        (k3, "Resolved", resolved_count, "#15803D"),
        (k4, "Escalated", escalated_count, "#B91C1C"),
    ]
    for col, label, val, color in kpis:
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value" style="color:{color};">{val}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # Filter Bar
    f1, f2 = st.columns([1.2, 1.2])
    customers = service.list_customers()
    cust_map = {c.id: c for c in customers}
    with f1:
        cust_filter = st.selectbox(
            "Filter by Customer",
            options=["ALL"] + [c.id for c in customers],
            format_func=lambda cid: "All Customers" if cid == "ALL" else f"{cust_map[cid].display_name} ({cust_map[cid].company})",
            key="dashboard_customer_filter",
        )
    with f2:
        status_filter = st.selectbox(
            "Filter by Status",
            options=["ALL", "Open", "Resolved", "Escalated"],
            format_func=lambda s: "All Statuses" if s == "ALL" else s,
            key="dashboard_status_filter",
        )

    filtered = service.list_tickets(
        customer_id=None if cust_filter == "ALL" else cust_filter,
        status=None if status_filter == "ALL" else status_filter,  # type: ignore[arg-type]
    )

    if not filtered:
        st.info("No support tickets match the selected filters.")
        return

    st.markdown(f'<div class="section-kicker">Showing {len(filtered)} Ticket(s)</div>', unsafe_allow_html=True)

    for ticket in filtered:
        cust = cust_map[ticket.customer_id]
        failed_steps = sum(1 for s in ticket.resolutions if s.outcome == "Failed")
        worked_steps = sum(1 for s in ticket.resolutions if s.outcome == "Worked")
        pending_steps = sum(1 for s in ticket.resolutions if s.outcome == "Pending")

        with st.container(border=True):
            top_left, top_right = st.columns([3.2, 1.5])
            with top_left:
                st.markdown(
                    f"""
                    <div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;margin-bottom:0.25rem;">
                        <code style="font-weight:700;">{html.escape(ticket.id)}</code>
                        {status_badge(ticket.status)}
                        {severity_badge(ticket.severity)}
                        <span class="badge badge-neutral">{html.escape(ticket.product_area)}</span>
                    </div>
                    <div style="font-size:0.96rem;font-weight:700;color:#0F172A;margin-bottom:0.2rem;">
                        {html.escape(ticket.summary)}
                    </div>
                    <div style="font-size:0.81rem;color:#475569;">
                        <strong>{html.escape(cust.display_name)}</strong> ({html.escape(cust.company)}) ·
                        {html.escape(cust.product_version)} · Updated {html.escape(ticket.updated_at)}
                    </div>
                    <div style="font-size:0.78rem;color:#64748B;margin-top:0.25rem;">
                        Troubleshooting steps: <strong>{failed_steps} Failed</strong> ·
                        <strong>{worked_steps} Worked</strong> · <strong>{pending_steps} Pending</strong>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with top_right:
                statuses: list[TicketStatus] = ["Open", "Resolved", "Escalated"]
                chosen_status = st.selectbox(
                    "Ticket Status",
                    options=statuses,
                    index=statuses.index(ticket.status),
                    key=f"dash_status_{ticket.id}",
                )
                if chosen_status != ticket.status:
                    service.update_ticket_status(ticket.id, chosen_status)
                    if chosen_status == "Escalated" and not service.get_handoff_for_issue(ticket.id):
                        convs = service.get_customer_conversations(ticket.customer_id)
                        target_conv = next((c for c in convs if c.issue_id == ticket.id), convs[0])
                        service.escalate_conversation(ticket.customer_id, target_conv.id)
                    st.toast(f"Ticket {ticket.id} status set to {chosen_status}.", icon="🎫")
                    st.rerun()

                if st.button(
                    "Open in Chat Console",
                    key=f"dash_open_chat_{ticket.id}",
                    use_container_width=True,
                ):
                    convs = service.get_customer_conversations(ticket.customer_id)
                    matching = [c for c in convs if c.issue_id == ticket.id]
                    st.session_state["_pending_customer_id"] = ticket.customer_id
                    st.session_state["_pending_conversation_id"] = (
                        matching[0].id if matching else convs[0].id
                    )
                    st.toast(
                        f"Switched to {cust.display_name} — open the 'Support Chat & Memory' tab.",
                        icon="💬",
                    )
                    st.rerun()

            if ticket.resolutions:
                with st.expander(f"View Troubleshooting Trail ({len(ticket.resolutions)} steps)", expanded=False):
                    for step in ticket.resolutions:
                        icon = {"Failed": "❌", "Worked": "✅", "Pending": "⏳"}.get(step.outcome, "•")
                        st.markdown(
                            f"- {icon} **{step.action}** — *{step.outcome}* ({step.confirmed_by}, {step.created_at})"
                            + (f" — {step.notes}" if step.notes else "")
                        )

            handoff = service.get_handoff_for_issue(ticket.id)
            if handoff:
                with st.expander(f"Human Escalation Summary ({handoff.id})", expanded=False):
                    render_handoff_card(handoff, key_prefix=f"dash_{ticket.id}")


def render_escalations_queue(service: SupportAgentService) -> None:
    """Render a dedicated overview of all active human escalation summaries."""
    handoffs = service.list_handoffs()
    if not handoffs:
        st.info("No human escalations in the queue right now.")
        return

    st.caption(f"{len(handoffs)} escalation handoff brief(s) ready for human specialists:")
    for handoff in handoffs:
        render_handoff_card(handoff, key_prefix="queue")


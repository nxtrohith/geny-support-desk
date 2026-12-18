"""Human Escalation Summary Panel component."""

from __future__ import annotations

import html
from typing import Optional
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.models import Conversation, Customer, Handoff, HandoffStatus, Issue
from src.ui.styles import severity_badge, status_badge


def _handoff_to_markdown(handoff: Handoff) -> str:
    steps_md = "\n".join(f"- {s}" for s in handoff.attempted_steps)
    return (
        f"# Human Escalation Brief ({handoff.id})\n\n"
        f"- **Ticket:** {handoff.issue_id}\n"
        f"- **Severity:** {handoff.severity}\n"
        f"- **Status:** {handoff.status}\n"
        f"- **Created:** {handoff.created_at}\n"
        f"- **Customer Context:** {handoff.customer_context}\n\n"
        f"## Escalation Reason\n{handoff.reason}\n\n"
        f"## Concise Summary\n{handoff.summary}\n\n"
        f"## Troubleshooting Already Attempted (Do Not Repeat)\n{steps_md}\n\n"
        f"## Recommended Next Action\n{handoff.recommended_next_action}\n"
    )


def render_handoff_card(handoff: Handoff, key_prefix: str = "active") -> None:
    """Render a clean structured Human Escalation Summary card."""
    steps_html = "".join(
        f"<li style='margin-bottom:0.2rem;'>{html.escape(step)}</li>"
        for step in handoff.attempted_steps
    )
    st.markdown(
        f"""
        <div class="escalation-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.4rem;">
                <div class="escalation-title">Human Escalation Summary · {html.escape(handoff.id)}</div>
                <div>{severity_badge(handoff.severity)} {status_badge(handoff.status)}</div>
            </div>
            <div style="margin-bottom:0.45rem;"><strong>Ticket:</strong> <code>{html.escape(handoff.issue_id)}</code> · <strong>Created:</strong> {html.escape(handoff.created_at)}</div>
            <div style="margin-bottom:0.45rem;"><strong>Escalation Reason:</strong> {html.escape(handoff.reason)}</div>
            <div style="margin-bottom:0.45rem;"><strong>Customer & Environment:</strong> {html.escape(handoff.customer_context)}</div>
            <div style="margin-bottom:0.45rem;"><strong>Summary:</strong> {html.escape(handoff.summary)}</div>
            <div style="margin-bottom:0.45rem;">
                <strong>Already Attempted (Do Not Repeat):</strong>
                <ul style="margin:0.25rem 0 0 1.15rem;padding:0;">{steps_html}</ul>
            </div>
            <div><strong>Recommended Next Action:</strong> {html.escape(handoff.recommended_next_action)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_status, col_download = st.columns([1.3, 1])
    with col_status:
        statuses: list[HandoffStatus] = ["Pending Handoff", "Assigned", "Resolved"]
        new_status = st.selectbox(
            "Handoff Queue Status",
            options=statuses,
            index=statuses.index(handoff.status),
            key=f"{key_prefix}_handoff_status_{handoff.id}",
        )
        if new_status != handoff.status:
            handoff.status = new_status
            st.toast(f"Escalation {handoff.id} updated to {new_status}", icon="📋")
            st.rerun()

    with col_download:
        st.markdown("<div style='height:1.7rem;'></div>", unsafe_allow_html=True)
        st.download_button(
            "Download Brief (.md)",
            data=_handoff_to_markdown(handoff),
            file_name=f"escalation_{handoff.issue_id}_{handoff.id}.md",
            mime="text/markdown",
            use_container_width=True,
            key=f"{key_prefix}_dl_{handoff.id}",
        )


def render_escalation_panel(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    active_issue: Optional[Issue],
) -> None:
    """Render the escalation panel for the active chat/issue, or offer a manual handoff trigger."""
    st.markdown("#### Human Escalation Summary")
    handoff = service.get_handoff_for_issue(active_issue.id if active_issue else None)

    if handoff is not None:
        render_handoff_card(handoff, key_prefix="side")
    else:
        st.markdown(
            """
            <div class="gsd-card-muted">
                <strong>No active escalation for this conversation.</strong><br/>
                High-risk requests (e.g., billing refunds, account unlocks, or unresolved blockers)
                automatically generate a human handoff summary, or you can escalate manually below.
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("Escalate this conversation to a human agent", expanded=False):
            reason = st.text_input(
                "Escalation reason",
                placeholder="e.g., Customer needs billing refund or engineering log trace",
                key=f"manual_esc_reason_{conversation.id}",
            )
            if st.button(
                "Create Escalation Handoff",
                type="secondary",
                use_container_width=True,
                key=f"manual_esc_btn_{conversation.id}",
            ):
                try:
                    new_ho = service.escalate_conversation(
                        customer.id, conversation.id, reason=reason.strip() or None
                    )
                    st.toast(f"Created human handoff {new_ho.id} for {new_ho.issue_id}", icon="🚨")
                    st.rerun()
                except AgentServiceError as exc:
                    st.error(str(exc))


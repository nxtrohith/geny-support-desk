"""Shopper-friendly Human Specialist Handoff card."""

from __future__ import annotations

import html
from typing import Optional
import streamlit as st

from src.agent_service import SupportAgentService
from src.models import Conversation, Customer, Handoff, Issue
from src.ui.styles import status_badge


def _handoff_to_markdown(handoff: Handoff) -> str:
    steps_md = "\n".join(f"- {s}" for s in handoff.attempted_steps)
    return (
        f"# Support Request Summary ({handoff.id})\n\n"
        f"- **Order / Request:** {handoff.issue_id}\n"
        f"- **Status:** {handoff.status}\n"
        f"- **Created:** {handoff.created_at}\n"
        f"- **Context:** {handoff.customer_context}\n\n"
        f"## Why it went to a specialist\n{handoff.reason}\n\n"
        f"## Summary\n{handoff.summary}\n\n"
        f"## Already Tried (Won't Be Repeated)\n{steps_md}\n\n"
        f"## Next Step\n{handoff.recommended_next_action}\n"
    )


def render_handoff_card(handoff: Handoff, key_prefix: str = "active") -> None:
    """Render a calm, reassuring handoff summary from the shopper's perspective."""
    steps_html = "".join(
        f"<li style='margin-bottom:0.2rem;'>{html.escape(step)}</li>"
        for step in handoff.attempted_steps
    )
    st.markdown(
        f"""
        <div class="escalation-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.4rem;">
                <div class="escalation-title">🙋 Shared With a Human Specialist</div>
                <div>{status_badge(handoff.status)}</div>
            </div>
            <div style="margin-bottom:0.4rem;"><strong>Summary sent so you don't repeat yourself:</strong> {html.escape(handoff.summary)}</div>
            <div style="margin-bottom:0.4rem;">
                <strong>Already attached:</strong>
                <ul style="margin:0.2rem 0 0 1.15rem;padding:0;">{steps_html}</ul>
            </div>
            <div><strong>What happens next:</strong> {html.escape(handoff.recommended_next_action)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.download_button(
        "Download My Summary (.md)",
        data=_handoff_to_markdown(handoff),
        file_name=f"support_summary_{handoff.issue_id}.md",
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
    """Show the specialist handoff card only when this order has been escalated."""
    handoff = service.get_handoff_for_issue(active_issue.id if active_issue else None)
    if handoff is not None:
        render_handoff_card(handoff, key_prefix="side")

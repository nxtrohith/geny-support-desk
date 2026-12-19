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
    steps_html = "".join(f"<li>{html.escape(step)}</li>" for step in handoff.attempted_steps)
    st.html(
        f"""
        <div class="escalation-card">
            <div class="escalation-top">
                <div class="escalation-title">Shared with a human specialist</div>
                <div>{status_badge(handoff.status)}</div>
            </div>
            <div class="escalation-block"><strong>Summary sent so you don't repeat yourself:</strong> {html.escape(handoff.summary)}</div>
            <div class="escalation-block">
                <strong>Already attached:</strong>
                <ul>{steps_html}</ul>
            </div>
            <div><strong>What happens next:</strong> {html.escape(handoff.recommended_next_action)}</div>
        </div>
        """
    )

    st.download_button(
        "Download my summary (.md)",
        data=_handoff_to_markdown(handoff),
        file_name=f"support_summary_{handoff.issue_id}.md",
        mime="text/markdown",
        icon=":material/download:",
        width="stretch",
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
        st.html('<div class="section-kicker">Specialist handoff</div>')
        render_handoff_card(handoff, key_prefix="side")

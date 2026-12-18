"""Customer Support Chat Interface component."""

from __future__ import annotations

import html
from typing import Optional
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.mock_data import DEMO_PROMPTS
from src.models import Conversation, Customer, Issue
from src.ui.styles import severity_badge, status_badge


def _dispatch_message(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    prompt_text: str,
    memory_enabled: bool,
    simulate_error: bool,
) -> None:
    """Invoke the AI agent Python function with loading status and clean error handling."""
    st.session_state["active_error"] = None
    try:
        label = (
            "Querying Hindsight memory & generating grounded reply..."
            if memory_enabled
            else "Generating stateless reply (memory disabled)..."
        )
        with st.status(label, expanded=False) as status:
            st.write("1. Identifying customer & classifying request...")
            if memory_enabled:
                st.write("2. Retrieving relevant Hindsight memories...")
            else:
                st.write("2. Skipping memory retrieval (stateless mode)...")
            result = service.send_customer_message(
                customer_id=customer.id,
                conversation_id=conversation.id,
                user_message=prompt_text,
                memory_enabled=memory_enabled,
                simulate_error=simulate_error,
                simulate_latency_s=0.35,
            )
            if memory_enabled:
                st.write(
                    f"3. Recalled {len(result.retrieved_memories)} memory item(s) · "
                    f"Stored {len(result.newly_stored_memories)} new fact(s)."
                )
            status.update(
                label=f"Completed in {result.latency_ms} ms ({result.classification})",
                state="complete",
                expanded=False,
            )
        st.session_state["last_turn_result"] = result
        st.rerun()
    except AgentServiceError as exc:
        st.session_state["active_error"] = str(exc)
        st.rerun()
    except Exception as exc:  # Defensive catch for unexpected runtime errors
        st.session_state["active_error"] = f"Unexpected error while contacting support agent: {exc}"
        st.rerun()


def render_chat_interface(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    active_issue: Optional[Issue],
    memory_enabled: bool,
) -> None:
    """Render the clean customer support chat interface."""
    # Active Conversation & Ticket Header Bar
    issue_html = ""
    if active_issue:
        issue_html = (
            f'<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;margin-top:0.3rem;">'
            f'  <span style="font-size:0.8rem;color:#475569;font-weight:600;">Ticket {html.escape(active_issue.id)}:</span>'
            f'  <span style="font-size:0.8rem;color:#0F172A;">{html.escape(active_issue.summary)}</span>'
            f'  {status_badge(active_issue.status)} {severity_badge(active_issue.severity)}'
            f'</div>'
        )
    else:
        issue_html = '<div style="font-size:0.8rem;color:#64748B;margin-top:0.25rem;">No ticket linked yet — a ticket will be tracked as issues arise.</div>'

    mode_badge = (
        '<span class="badge badge-memory-on">Hindsight Memory ON</span>'
        if memory_enabled
        else '<span class="badge badge-memory-off">Stateless Mode (Memory OFF)</span>'
    )

    st.markdown(
        f"""
        <div class="gsd-card" style="padding:0.8rem 1rem;margin-bottom:0.75rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                <div style="font-size:1rem;font-weight:700;color:#0F172A;">{html.escape(conversation.title)}</div>
                <div style="display:flex;align-items:center;gap:0.4rem;">{mode_badge} {status_badge(conversation.status)}</div>
            </div>
            {issue_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Quick Ticket Action Row (when linked to an issue)
    if active_issue:
        act_c1, act_c2, act_c3 = st.columns([1, 1, 2])
        with act_c1:
            if active_issue.status != "Resolved":
                if st.button(
                    "Mark Ticket Resolved",
                    key=f"chat_resolve_{active_issue.id}",
                    use_container_width=True,
                ):
                    service.update_ticket_status(active_issue.id, "Resolved")
                    conversation.status = "Closed"
                    st.toast(f"Ticket {active_issue.id} marked Resolved.", icon="✅")
                    st.rerun()
            else:
                if st.button(
                    "Reopen Ticket",
                    key=f"chat_reopen_{active_issue.id}",
                    use_container_width=True,
                ):
                    service.update_ticket_status(active_issue.id, "Open")
                    conversation.status = "Active"
                    st.toast(f"Ticket {active_issue.id} reopened.", icon="🔄")
                    st.rerun()
        with act_c2:
            if active_issue.status != "Escalated":
                if st.button(
                    "Escalate to Human",
                    key=f"chat_escalate_{active_issue.id}",
                    use_container_width=True,
                ):
                    ho = service.escalate_conversation(customer.id, conversation.id)
                    st.toast(f"Escalated {active_issue.id} (Handoff {ho.id}).", icon="🚨")
                    st.rerun()
        with act_c3:
            st.caption(f"Product area: {active_issue.product_area} · Updated {active_issue.updated_at}")

    # Recoverable Error Display Banner
    if st.session_state.get("active_error"):
        err_col, dismiss_col = st.columns([5, 1])
        with err_col:
            st.error(st.session_state["active_error"], icon="⚠️")
        with dismiss_col:
            if st.button("Dismiss", key="dismiss_error_btn", use_container_width=True):
                st.session_state["active_error"] = None
                st.rerun()

    # Message Feed
    chat_box = st.container(height=420, border=True)
    with chat_box:
        if not conversation.messages:
            st.markdown(
                f"""
                <div class="gsd-card-muted" style="margin-top:0.5rem;">
                    <strong>Ready for {html.escape(customer.display_name)}'s next interaction</strong><br/>
                    Type a message below or click one of the <strong>Quick Demo Prompts</strong> to test
                    how the agent behaves with <strong>Hindsight Memory {'Enabled' if memory_enabled else 'Disabled'}</strong>.
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for msg in conversation.messages:
                avatar = "👤" if msg.role == "customer" else "🤖"
                role_name = "user" if msg.role == "customer" else "assistant"
                with st.chat_message(role_name, avatar=avatar):
                    st.markdown(msg.content)

                    if msg.role == "customer":
                        st.markdown(
                            f'<div class="msg-meta-bar"><span>{html.escape(customer.display_name)}</span> · <span>{html.escape(msg.created_at)}</span></div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        cls_badge = (
                            f'<span class="badge badge-neutral">{html.escape(msg.classification)}</span>'
                            if msg.classification
                            else ""
                        )
                        if msg.memory_enabled:
                            mem_badge = (
                                f'<span class="badge badge-memory-on">'
                                f'Memory ON · {len(msg.retrieved_memory_ids)} recalled · {len(msg.new_memory_ids)} saved'
                                f'</span>'
                            )
                        else:
                            mem_badge = '<span class="badge badge-memory-off">Stateless · 0 recalled</span>'

                        st.markdown(
                            f'<div class="msg-meta-bar">{mem_badge} {cls_badge} <span>{html.escape(msg.created_at)}</span></div>',
                            unsafe_allow_html=True,
                        )

    # Quick Demo Prompts (one-click scenario triggers)
    prompts = DEMO_PROMPTS.get(customer.id, [])
    selected_quick_prompt: Optional[str] = None
    if prompts:
        st.markdown('<div class="section-kicker">Quick Demo Prompts</div>', unsafe_allow_html=True)
        cols = st.columns(min(len(prompts), 2))
        for idx, item in enumerate(prompts):
            with cols[idx % len(cols)]:
                if st.button(
                    item["label"],
                    key=f"quick_prompt_{customer.id}_{conversation.id}_{idx}",
                    use_container_width=True,
                    help=item["prompt"],
                ):
                    selected_quick_prompt = item["prompt"]

    # Chat Input
    typed_prompt = st.chat_input(
        f"Message as {customer.display_name}...",
        key=f"chat_input_{conversation.id}",
    )

    incoming = selected_quick_prompt or typed_prompt
    if incoming:
        _dispatch_message(
            service=service,
            customer=customer,
            conversation=conversation,
            prompt_text=incoming,
            memory_enabled=memory_enabled,
            simulate_error=st.session_state.get("simulate_error", False),
        )


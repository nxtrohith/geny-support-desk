"""Shopper-friendly Customer Support Chat Interface."""

from __future__ import annotations

import html
from typing import Optional
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.models import Conversation, Customer, Issue
from src.ui.styles import status_badge


def _dispatch_message(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    prompt_text: str,
    memory_enabled: bool,
    simulate_error: bool,
) -> None:
    st.session_state["active_error"] = None
    try:
        label = (
            "Checking your order & memory..."
            if memory_enabled
            else "Generating reply (without memory)..."
        )
        with st.status(label, expanded=False) as status:
            result = service.send_customer_message(
                customer_id=customer.id,
                conversation_id=conversation.id,
                user_message=prompt_text,
                memory_enabled=memory_enabled,
                simulate_error=simulate_error,
                simulate_latency_s=0.35,
            )
            status.update(
                label=f"Replied in {result.latency_ms} ms",
                state="complete",
                expanded=False,
            )
        st.session_state["last_turn_result"] = result
        st.rerun()
    except AgentServiceError as exc:
        st.session_state["active_error"] = str(exc)
        st.rerun()
    except Exception as exc:
        st.session_state["active_error"] = f"Something went wrong: {exc}"
        st.rerun()


def render_chat_interface(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    active_issue: Optional[Issue],
    memory_enabled: bool,
) -> None:
    """Render the clean shopper-facing support chat."""
    if active_issue:
        order_ref = active_issue.order_id or active_issue.id
        item_label = active_issue.item_name or customer.product_version
        order_line = (
            f'<div style="font-size:0.83rem;color:#475569;margin-top:0.25rem;">'
            f'  <strong>Order {html.escape(order_ref)}</strong> · {html.escape(item_label)}'
            f'  <span style="color:#94A3B8;"> · </span>{html.escape(active_issue.summary)}'
            f'</div>'
        )
    else:
        order_line = (
            '<div style="font-size:0.83rem;color:#64748B;margin-top:0.25rem;">'
            'Ask anything about your orders, returns, replacements, or deliveries.'
            '</div>'
        )

    mode_badge = (
        '<span class="badge badge-memory-on">Memory ON</span>'
        if memory_enabled
        else '<span class="badge badge-memory-off">Memory OFF</span>'
    )

    st.markdown(
        f"""
        <div class="gsd-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                <div style="font-size:1.02rem;font-weight:700;color:#0F172A;">{html.escape(conversation.title)}</div>
                <div style="display:flex;align-items:center;gap:0.4rem;">{mode_badge} {status_badge(active_issue.status if active_issue else conversation.status)}</div>
            </div>
            {order_line}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Error banner
    if st.session_state.get("active_error"):
        err_col, dismiss_col = st.columns([5, 1])
        with err_col:
            st.error(st.session_state["active_error"], icon="⚠️")
        with dismiss_col:
            if st.button("Dismiss", key="dismiss_error_btn", use_container_width=True):
                st.session_state["active_error"] = None
                st.rerun()

    # Chat message feed
    chat_box = st.container(height=420, border=True)
    with chat_box:
        if not conversation.messages:
            first_name = customer.display_name.split()[0]
            mode_tip = (
                "I remember your order and what you already tried — no need to repeat yourself."
                if memory_enabled
                else "Memory is turned <strong>OFF</strong> right now, so I'll respond like a regular chatbot that starts from scratch."
            )
            st.markdown(
                f"""
                <div class="gsd-card-muted" style="margin-top:0.5rem;">
                    <strong>Hi {html.escape(first_name)}! How can we help today?</strong><br/>
                    {mode_tip}<br/><br/>
                    Tap one of the quick buttons below or type your own message to try it out.
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for msg in conversation.messages:
                avatar = "🙂" if msg.role == "customer" else "🛍️"
                role_name = "user" if msg.role == "customer" else "assistant"
                with st.chat_message(role_name, avatar=avatar):
                    st.markdown(msg.content)
                    if msg.role == "customer":
                        st.markdown(
                            f'<div class="msg-meta-bar"><span>You</span> · <span>{html.escape(msg.created_at)}</span></div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        if msg.memory_enabled:
                            mem_badge = (
                                f'<span class="badge badge-memory-on">'
                                f'Used {len(msg.retrieved_memory_ids)} saved · Saved {len(msg.new_memory_ids)} new'
                                f'</span>'
                            )
                        else:
                            mem_badge = '<span class="badge badge-memory-off">No memory used</span>'
                        st.markdown(
                            f'<div class="msg-meta-bar">{mem_badge} <span>ShopEase Assistant · {html.escape(msg.created_at)}</span></div>',
                            unsafe_allow_html=True,
                        )

    # Subtle bottom actions (friendly shopper wording)
    if active_issue:
        a1, a2 = st.columns(2)
        with a1:
            if active_issue.status != "Resolved":
                if st.button("Mark This Fixed", key=f"chat_resolve_{active_issue.id}", use_container_width=True):
                    service.update_ticket_status(active_issue.id, "Resolved")
                    conversation.status = "Closed"
                    st.toast("Marked as Resolved!", icon="✅")
                    st.rerun()
            else:
                if st.button("Reopen Help Request", key=f"chat_reopen_{active_issue.id}", use_container_width=True):
                    service.update_ticket_status(active_issue.id, "Open")
                    conversation.status = "Active"
                    st.toast("Request reopened.", icon="🔄")
                    st.rerun()
        with a2:
            if active_issue.status != "Escalated":
                if st.button("Talk to a Human Specialist", key=f"chat_escalate_{active_issue.id}", use_container_width=True):
                    service.escalate_conversation(customer.id, conversation.id)
                    st.toast("Connected you to a human specialist!", icon="🙋")
                    st.rerun()

    # Chat Input
    typed_prompt = st.chat_input(
        "Type a message about your order, return, or refund...",
        key=f"chat_input_{conversation.id}",
    )

    incoming = typed_prompt
    if incoming:
        _dispatch_message(
            service=service,
            customer=customer,
            conversation=conversation,
            prompt_text=incoming,
            memory_enabled=memory_enabled,
            simulate_error=st.session_state.get("simulate_error", False),
        )

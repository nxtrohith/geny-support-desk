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
            "Recalling your history and drafting a reply..."
            if memory_enabled
            else "Drafting a reply without memory..."
        )
        with st.status(label, expanded=True) as status:
            st.write(
                ":material/psychology: Searching saved memories"
                if memory_enabled
                else ":material/block: Memory is off. Nothing will be recalled or saved"
            )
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
        if memory_enabled:
            st.toast(
                f"Recalled {len(result.retrieved_memories)} · saved {len(result.newly_stored_memories)} new",
                icon=":material/psychology:",
            )
        else:
            st.toast("Replied without memory", icon=":material/block:")
        st.rerun()
    except AgentServiceError as exc:
        st.session_state["active_error"] = str(exc)
        st.rerun()
    except Exception as exc:
        st.session_state["active_error"] = f"Something went wrong: {exc}"
        st.rerun()


def _quick_prompts(customer: Customer, active_issue: Optional[Issue]) -> list[tuple[str, str]]:
    return [
        (":material/build:", "It's not working. What can I try?"),
        (":material/history:", "What have I already tried?"),
        (":material/local_shipping:", "Where is my order?"),
        (":material/currency_exchange:", "I want an instant refund."),
    ]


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
            f'<div class="chat-head-sub">'
            f'<strong>Order {html.escape(order_ref)}</strong> · {html.escape(item_label)}'
            f' · {html.escape(active_issue.summary)}'
            f'</div>'
        )
    else:
        order_line = (
            '<div class="chat-head-sub">'
            'Ask anything about your orders, returns, replacements, or deliveries.'
            '</div>'
        )

    mode_badge = (
        '<span class="badge badge-memory-on">Memory ON</span>'
        if memory_enabled
        else '<span class="badge badge-memory-off">Memory OFF</span>'
    )

    st.html(
        f"""
        <div class="gsd-card" style="margin-bottom:0.6rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                <div class="chat-head-title">{html.escape(conversation.title)}</div>
                <div style="display:flex;align-items:center;gap:0.4rem;">{mode_badge} {status_badge(active_issue.status if active_issue else conversation.status)}</div>
            </div>
            {order_line}
        </div>
        """
    )

    # Error banner
    if st.session_state.get("active_error"):
        err_col, dismiss_col = st.columns([5, 1], vertical_alignment="center")
        with err_col:
            st.error(
                st.session_state["active_error"],
                title="We couldn't send that message",
                icon=":material/error:",
            )
        with dismiss_col:
            if st.button("Dismiss", key="dismiss_error_btn", width="stretch"):
                st.session_state["active_error"] = None
                st.rerun()

    # Chat message feed
    chat_box = st.container(height=440, border=True, key="chat_feed")
    with chat_box:
        if not conversation.messages:
            first_name = customer.display_name.split()[0]
            mode_tip = (
                "I remember your order and what you already tried, so you never have to repeat yourself."
                if memory_enabled
                else "Memory is <strong>OFF</strong>, so I'll answer like a regular chatbot that starts from scratch."
            )
            st.html(
                f"""
                <div class="chat-empty">
                    <strong>Hi {html.escape(first_name)}! How can we help today?</strong><br/>
                    {mode_tip}<br/><br/>
                    Pick a suggestion below or type your own message.
                </div>
                """
            )
        else:
            for msg in conversation.messages:
                avatar = ":material/person:" if msg.role == "customer" else ":material/support_agent:"
                role_name = "user" if msg.role == "customer" else "assistant"
                with st.chat_message(role_name, avatar=avatar):
                    st.markdown(msg.content)
                    if msg.role == "customer":
                        st.html(
                            f'<div class="msg-meta-bar"><span>You · {html.escape(msg.created_at)}</span></div>'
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
                        st.html(
                            f'<div class="msg-meta-bar">{mem_badge} <span>ShopEase Assistant · {html.escape(msg.created_at)}</span></div>'
                        )

    # Quick prompts (one click demo)
    st.html('<div class="section-kicker" style="margin-top:0.2rem;">Try asking</div>')
    prompt_cols = st.columns(2)
    clicked_prompt: Optional[str] = None
    for idx, (icon, text) in enumerate(_quick_prompts(customer, active_issue)):
        with prompt_cols[idx % 2]:
            if st.button(
                text,
                key=f"quick_prompt_{conversation.id}_{idx}",
                icon=icon,
                width="stretch",
            ):
                clicked_prompt = text

    # Bottom actions
    if active_issue:
        a1, a2 = st.columns(2)
        with a1:
            if active_issue.status != "Resolved":
                if st.button(
                    "Mark this fixed",
                    key=f"chat_resolve_{active_issue.id}",
                    icon=":material/task_alt:",
                    width="stretch",
                ):
                    service.update_ticket_status(active_issue.id, "Resolved")
                    conversation.status = "Closed"
                    st.toast("Marked as resolved", icon=":material/check_circle:")
                    st.rerun()
            else:
                if st.button(
                    "Reopen help request",
                    key=f"chat_reopen_{active_issue.id}",
                    icon=":material/replay:",
                    width="stretch",
                ):
                    service.update_ticket_status(active_issue.id, "Open")
                    conversation.status = "Active"
                    st.toast("Request reopened", icon=":material/refresh:")
                    st.rerun()
        with a2:
            if active_issue.status != "Escalated":
                if st.button(
                    "Talk to a human specialist",
                    key=f"chat_escalate_{active_issue.id}",
                    icon=":material/support_agent:",
                    width="stretch",
                ):
                    service.escalate_conversation(customer.id, conversation.id)
                    st.toast("Connected you to a human specialist", icon=":material/support_agent:")
                    st.rerun()

    # Chat input
    typed_prompt = st.chat_input(
        "Type a message about your order, return, or refund...",
        key=f"chat_input_{conversation.id}",
    )

    incoming = typed_prompt or clicked_prompt
    if incoming:
        _dispatch_message(
            service=service,
            customer=customer,
            conversation=conversation,
            prompt_text=incoming,
            memory_enabled=memory_enabled,
            simulate_error=st.session_state.get("simulate_error", False),
        )

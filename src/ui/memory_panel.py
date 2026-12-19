"""Live AI Memory Workflow Panel (split-screen right side for the hackathon demo)."""

from __future__ import annotations

from typing import Optional
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.models import AgentTurnResult, Conversation, Customer, Issue, MemoryItem
from src.ui.styles import memory_card_html, step_row_html, workflow_strip_html


def _resolve_displayed_memories(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    last_turn: Optional[AgentTurnResult],
    memory_enabled: bool,
) -> tuple[list[MemoryItem], list[MemoryItem], bool]:
    if last_turn is not None and last_turn.assistant_message.conversation_id == conversation.id:
        return (
            last_turn.retrieved_memories,
            last_turn.newly_stored_memories,
            last_turn.memory_enabled,
        )

    assistant_msgs = [m for m in conversation.messages if m.role == "assistant"]
    if assistant_msgs:
        latest = assistant_msgs[-1]
        retrieved = service.get_memories_by_ids(customer.id, latest.retrieved_memory_ids)
        stored = service.get_memories_by_ids(customer.id, latest.new_memory_ids)
        return retrieved, stored, bool(latest.memory_enabled)

    if memory_enabled:
        active_mems = service.get_customer_memories(customer.id, include_superseded=False)
        return active_mems[:4], [], True

    return [], [], False


def _empty(text: str) -> None:
    st.html(f'<div class="gsd-card-muted">{text}</div>')


def render_memory_panel(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    active_issue: Optional[Issue],
    last_turn: Optional[AgentTurnResult],
    memory_enabled: bool,
) -> None:
    """Render the 4-step workflow and 'What we remember' panel."""
    st.html(
        '<div class="panel-title">Live memory workflow</div>'
        '<div class="panel-sub">Watch the assistant recall, skip, reply and remember on every message.</div>'
    )

    retrieved, newly_stored, turn_mem_enabled = _resolve_displayed_memories(
        service, customer, conversation, last_turn, memory_enabled
    )

    steps = list(active_issue.resolutions) if active_issue else []
    if not steps:
        for iss in service.list_tickets(customer_id=customer.id):
            steps.extend(iss.resolutions)
    failed_count = sum(1 for s in steps if s.outcome == "Failed")

    effective_mem_on = memory_enabled and (turn_mem_enabled if conversation.messages else True)

    # 1. Visual 4-step workflow stepper
    st.html(
        workflow_strip_html(
            memory_enabled=effective_mem_on,
            recalled_count=len(retrieved),
            failed_count=failed_count if effective_mem_on else 0,
            saved_count=len(newly_stored),
            has_messages=bool(conversation.messages),
        )
    )

    # 2. Already-tried steps
    st.html('<div class="section-kicker" style="margin-top:0.2rem;">Already tried</div>')
    if steps:
        for step in steps:
            st.html(step_row_html(step))
    else:
        _empty("Nothing tried yet for this order. Failed fixes will appear here and won't be suggested again.")

    # 3. What we remember
    all_active = service.get_customer_memories(customer.id, include_superseded=False)
    st.html('<div class="section-kicker">What we remember</div>')
    tab_recalled, tab_new, tab_all = st.tabs(
        [
            f":material/search: Recalled ({len(retrieved)})",
            f":material/add_circle: Saved now ({len(newly_stored)})",
            f":material/psychology: All ({len(all_active)})",
        ]
    )

    with tab_recalled:
        if not effective_mem_on:
            _empty(
                "<strong>Memory is OFF.</strong><br/>Nothing from past chats was recalled. "
                "Turn on <em>Remember my history</em> in the sidebar to see how the reply changes."
            )
        elif not retrieved:
            _empty("No past details were needed for this reply yet.")
        else:
            st.caption(
                "Ready to recall on your next message:"
                if not conversation.messages
                else "Used to personalize the latest reply:"
            )
            for mem in retrieved:
                st.html(memory_card_html(mem, highlight_new=False))

    with tab_new:
        if not effective_mem_on:
            _empty("Saving new details is paused while Memory is OFF.")
        elif not newly_stored:
            _empty("Send a message to watch new order details and outcomes get saved here.")
        else:
            st.caption("Saved from the latest message:")
            for mem in newly_stored:
                st.html(memory_card_html(mem, highlight_new=True))

    with tab_all:
        superseded = [
            m
            for m in service.get_customer_memories(customer.id, include_superseded=True)
            if m.superseded
        ]
        if not all_active:
            _empty("Nothing saved yet for this account.")
        else:
            for mem in reversed(all_active):
                st.html(memory_card_html(mem, highlight_new=mem.is_new))

            with st.expander("Update a saved detail", icon=":material/edit:", expanded=False):
                mem_options = {m.id: f"[{m.category}] {m.content[:50]}..." for m in all_active}
                selected_mem_id = st.selectbox(
                    "Choose detail",
                    options=list(mem_options.keys()),
                    format_func=lambda mid: mem_options[mid],
                    key=f"correct_mem_select_{customer.id}",
                )
                current_text = next(m.content for m in all_active if m.id == selected_mem_id)
                updated_text = st.text_area(
                    "New detail",
                    value=current_text,
                    height=75,
                    key=f"correct_mem_text_{customer.id}_{selected_mem_id}",
                )
                if st.button(
                    "Save update",
                    key=f"save_correction_{customer.id}",
                    icon=":material/save:",
                    type="primary",
                ):
                    try:
                        with st.spinner("Updating memory..."):
                            service.correct_memory_fact(customer.id, selected_mem_id, updated_text)
                        st.toast("Updated. The older detail was replaced.", icon=":material/check_circle:")
                        st.rerun()
                    except AgentServiceError as exc:
                        st.error(str(exc), icon=":material/error:")

        if superseded:
            with st.expander(f"Old / replaced details ({len(superseded)})", icon=":material/history:", expanded=False):
                for old_mem in superseded:
                    st.caption(f"~~[{old_mem.category}] {old_mem.content}~~ ({old_mem.timestamp})")

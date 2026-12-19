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


def render_memory_panel(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    active_issue: Optional[Issue],
    last_turn: Optional[AgentTurnResult],
    memory_enabled: bool,
) -> None:
    """Render the clean 4-step workflow and 'What We Remember' panel."""
    st.markdown("#### Live AI Memory Workflow")
    st.caption("See how the assistant remembers your history so you don't repeat yourself.")

    retrieved, newly_stored, turn_mem_enabled = _resolve_displayed_memories(
        service, customer, conversation, last_turn, memory_enabled
    )

    steps = active_issue.resolutions if active_issue else []
    if not steps:
        for iss in service.list_tickets(customer_id=customer.id):
            steps.extend(iss.resolutions)
    failed_count = sum(1 for s in steps if s.outcome == "Failed")

    effective_mem_on = memory_enabled and (turn_mem_enabled if conversation.messages else True)

    # 1. Visual 4-Step Workflow Strip
    st.markdown(
        workflow_strip_html(
            memory_enabled=effective_mem_on,
            recalled_count=len(retrieved),
            failed_count=failed_count if effective_mem_on else 0,
            saved_count=len(newly_stored),
            has_messages=bool(conversation.messages),
        ),
        unsafe_allow_html=True,
    )

    # 2. Already Tried Steps
    st.markdown('<div class="section-kicker">Already Tried</div>', unsafe_allow_html=True)
    if steps:
        for step in steps:
            st.markdown(step_row_html(step), unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="gsd-card-muted">Nothing tried yet for this order.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.25rem;'></div>", unsafe_allow_html=True)

    # 3. What We Remember Tabs
    all_active = service.get_customer_memories(customer.id, include_superseded=False)
    tab_recalled, tab_new, tab_all = st.tabs(
        [
            f"Recalled ({len(retrieved)})",
            f"Saved Now ({len(newly_stored)})",
            f"All ({len(all_active)})",
        ]
    )

    with tab_recalled:
        if not effective_mem_on:
            st.markdown(
                """
                <div class="gsd-card-muted">
                    <strong>Memory is OFF</strong><br/>
                    Nothing from past chats was recalled. Flip <em>Remember my history</em> ON in the
                    sidebar to see how the reply changes!
                </div>
                """,
                unsafe_allow_html=True,
            )
        elif not retrieved:
            st.markdown(
                '<div class="gsd-card-muted">No past details needed for this reply yet.</div>',
                unsafe_allow_html=True,
            )
        else:
            if not conversation.messages:
                st.caption("Ready to recall on your next message:")
            else:
                st.caption("Used to personalize the latest reply:")
            for mem in retrieved:
                st.markdown(memory_card_html(mem, highlight_new=False), unsafe_allow_html=True)

    with tab_new:
        if not effective_mem_on:
            st.markdown(
                '<div class="gsd-card-muted">Saving new details is paused while Memory is OFF.</div>',
                unsafe_allow_html=True,
            )
        elif not newly_stored:
            st.markdown(
                '<div class="gsd-card-muted">Send a message to watch new order details and outcomes get saved here.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption("Saved from the latest message:")
            for mem in newly_stored:
                st.markdown(memory_card_html(mem, highlight_new=True), unsafe_allow_html=True)

    with tab_all:
        superseded = [
            m
            for m in service.get_customer_memories(customer.id, include_superseded=True)
            if m.superseded
        ]
        if not all_active:
            st.markdown(
                '<div class="gsd-card-muted">Nothing saved yet for your account.</div>',
                unsafe_allow_html=True,
            )
        else:
            for mem in reversed(all_active):
                st.markdown(memory_card_html(mem, highlight_new=mem.is_new), unsafe_allow_html=True)

            with st.expander("Update a saved detail", expanded=False):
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
                if st.button("Save Update", key=f"save_correction_{customer.id}"):
                    try:
                        service.correct_memory_fact(customer.id, selected_mem_id, updated_text)
                        st.toast("Updated! Older detail replaced.", icon="✅")
                        st.rerun()
                    except AgentServiceError as exc:
                        st.error(str(exc))

        if superseded:
            with st.expander(f"Old / Replaced Details ({len(superseded)})", expanded=False):
                for old_mem in superseded:
                    st.caption(f"~~[{old_mem.category}] {old_mem.content}~~ ({old_mem.timestamp})")

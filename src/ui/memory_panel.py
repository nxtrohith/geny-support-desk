"""Memory Visualization Panel: Retrieved memories, newly stored memories, attempted steps."""

from __future__ import annotations

from typing import Optional
import streamlit as st

from src.agent_service import AgentServiceError, SupportAgentService
from src.models import AgentTurnResult, Conversation, Customer, Issue, MemoryItem
from src.ui.styles import memory_card_html, step_row_html


def _resolve_displayed_memories(
    service: SupportAgentService,
    customer: Customer,
    conversation: Conversation,
    last_turn: Optional[AgentTurnResult],
    memory_enabled: bool,
) -> tuple[list[MemoryItem], list[MemoryItem], bool]:
    """Determine retrieved and newly stored memories to display for the current state."""
    if last_turn is not None and last_turn.assistant_message.conversation_id == conversation.id:
        return (
            last_turn.retrieved_memories,
            last_turn.newly_stored_memories,
            last_turn.memory_enabled,
        )

    # Otherwise derive from the latest assistant message in this conversation (if any)
    assistant_msgs = [m for m in conversation.messages if m.role == "assistant"]
    if assistant_msgs:
        latest = assistant_msgs[-1]
        retrieved = service.get_memories_by_ids(customer.id, latest.retrieved_memory_ids)
        stored = service.get_memories_by_ids(customer.id, latest.new_memory_ids)
        return retrieved, stored, bool(latest.memory_enabled)

    # Fresh empty conversation: preview available memories that will be recalled if enabled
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
    """Render the live Hindsight Memory Visualization Panel alongside the chat."""
    st.markdown("#### Memory & Context Inspector")

    retrieved, newly_stored, turn_mem_enabled = _resolve_displayed_memories(
        service, customer, conversation, last_turn, memory_enabled
    )

    # 1. Previously Attempted Troubleshooting Steps (Highlighted prominently)
    st.markdown('<div class="section-kicker">Previously Attempted Troubleshooting Steps</div>', unsafe_allow_html=True)
    steps = active_issue.resolutions if active_issue else []
    if not steps:
        # Check across all customer issues if active conversation has no linked issue steps
        all_cust_issues = service.list_tickets(customer_id=customer.id)
        for iss in all_cust_issues:
            steps.extend(iss.resolutions)

    if steps:
        failed_count = sum(1 for s in steps if s.outcome == "Failed")
        worked_count = sum(1 for s in steps if s.outcome == "Worked")
        st.caption(
            f"{len(steps)} recorded step(s) · {failed_count} failed (avoid repeating) · {worked_count} confirmed worked"
        )
        for step in steps:
            st.markdown(step_row_html(step), unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="gsd-card-muted">No troubleshooting steps recorded for this ticket yet.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

    # 2. Tabbed view for Retrieved Memories, Newly Stored Memories, and Full Memory Bank
    tab_retrieved, tab_new, tab_all = st.tabs(
        [
            f"Retrieved ({len(retrieved)})",
            f"Newly Stored ({len(newly_stored)})",
            f"All ({len(service.get_customer_memories(customer.id))})",
        ]
    )

    with tab_retrieved:
        if not memory_enabled or not turn_mem_enabled:
            st.markdown(
                """
                <div class="gsd-card-muted">
                    <strong>Memory Disabled (Stateless Mode)</strong><br/>
                    0 customer memories were retrieved for this response. Toggle
                    <em>Enable Hindsight Memory</em> ON in the sidebar to compare how
                    recalled facts change the agent's answer.
                </div>
                """,
                unsafe_allow_html=True,
            )
        elif not retrieved:
            st.markdown(
                '<div class="gsd-card-muted">No prior memories were retrieved on this turn (first contact or no relevant match).</div>',
                unsafe_allow_html=True,
            )
        else:
            if not conversation.messages:
                st.caption("Ready in Hindsight — these memories will be recalled on the next message:")
            else:
                st.caption("Recalled from Hindsight before drafting the latest reply:")
            for mem in retrieved:
                st.markdown(memory_card_html(mem, highlight_new=False), unsafe_allow_html=True)

    with tab_new:
        if not memory_enabled:
            st.markdown(
                '<div class="gsd-card-muted">Memory writes are paused while Hindsight Memory is disabled.</div>',
                unsafe_allow_html=True,
            )
        elif not newly_stored:
            st.markdown(
                '<div class="gsd-card-muted">Send a customer message to see durable facts & confirmed outcomes extracted and stored here.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption("Compact durable facts extracted & written after the latest interaction:")
            for mem in newly_stored:
                st.markdown(memory_card_html(mem, highlight_new=True), unsafe_allow_html=True)

    with tab_all:
        all_active = service.get_customer_memories(customer.id, include_superseded=False)
        superseded = [
            m
            for m in service.get_customer_memories(customer.id, include_superseded=True)
            if m.superseded
        ]
        if not all_active:
            st.markdown(
                '<div class="gsd-card-muted">No stored memories for this customer yet.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption(f"Active Hindsight memories for {customer.display_name} ({len(all_active)}):")
            for mem in reversed(all_active):
                st.markdown(memory_card_html(mem, highlight_new=mem.is_new), unsafe_allow_html=True)

            # Inline fact correction control (per PDF build checklist)
            with st.expander("Correct a remembered fact", expanded=False):
                mem_options = {m.id: f"[{m.category}] {m.content[:55]}..." for m in all_active}
                selected_mem_id = st.selectbox(
                    "Select memory to correct",
                    options=list(mem_options.keys()),
                    format_func=lambda mid: mem_options[mid],
                    key=f"correct_mem_select_{customer.id}",
                )
                current_text = next(m.content for m in all_active if m.id == selected_mem_id)
                updated_text = st.text_area(
                    "Updated fact",
                    value=current_text,
                    height=80,
                    key=f"correct_mem_text_{customer.id}_{selected_mem_id}",
                )
                if st.button("Save Correction", key=f"save_correction_{customer.id}"):
                    try:
                        service.correct_memory_fact(customer.id, selected_mem_id, updated_text)
                        st.toast("Memory updated — older fact marked superseded.", icon="✅")
                        st.rerun()
                    except AgentServiceError as exc:
                        st.error(str(exc))

        if superseded:
            with st.expander(f"Superseded / Outdated Facts ({len(superseded)})", expanded=False):
                for old_mem in superseded:
                    st.caption(f"~~[{old_mem.category}] {old_mem.content}~~ ({old_mem.timestamp})")


"""Automated tests for the mock SupportAgentService and Streamlit AppTest smoke suite."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.agent_service import AgentServiceError, SupportAgentService

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_cross_session_recall_and_failed_step_avoidance() -> None:
    svc = SupportAgentService()
    new_conv = svc.start_new_conversation("cust_maya")

    res = svc.send_customer_message(
        customer_id="cust_maya",
        conversation_id=new_conv.id,
        user_message="Hi again, my large video uploads are still stalling around 60%.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.memory_enabled is True
    assert len(res.retrieved_memories) >= 3
    assert len(res.newly_stored_memories) >= 1
    assert "v4.2.1" in res.assistant_message.content
    assert "Chunked Transfer Mode" in res.assistant_message.content
    # Should acknowledge skipped failed steps, not ask for OS/version again
    assert "Which version of CloudVault" not in res.assistant_message.content


def test_stateless_mode_contrast_no_memory_retrieved_or_stored() -> None:
    svc = SupportAgentService()
    new_conv = svc.start_new_conversation("cust_maya")
    before_mem_count = len(svc.get_customer_memories("cust_maya"))

    res = svc.send_customer_message(
        customer_id="cust_maya",
        conversation_id=new_conv.id,
        user_message="My large video uploads are still stalling around 60%.",
        memory_enabled=False,
        simulate_latency_s=0.0,
    )

    assert res.memory_enabled is False
    assert res.retrieved_memories == []
    assert res.newly_stored_memories == []
    assert len(svc.get_customer_memories("cust_maya")) == before_mem_count
    assert "clearing your local upload cache" in res.assistant_message.content


def test_resolution_updates_ticket_and_stores_verified_memory() -> None:
    svc = SupportAgentService()
    convs = svc.get_customer_conversations("cust_maya")
    active_conv = convs[0]

    res = svc.send_customer_message(
        customer_id="cust_maya",
        conversation_id=active_conv.id,
        user_message="Chunked Transfer Mode worked — the 800MB upload finished cleanly!",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.active_issue is not None
    assert res.active_issue.status == "Resolved"
    assert any(m.category == "Verified Resolution" for m in res.newly_stored_memories)
    assert any(s.outcome == "Worked" for s in res.active_issue.resolutions)


def test_escalation_creates_handoff_summary() -> None:
    svc = SupportAgentService()
    new_conv = svc.start_new_conversation("cust_maya")

    res = svc.send_customer_message(
        customer_id="cust_maya",
        conversation_id=new_conv.id,
        user_message="Please issue a 50% refund on my Pro subscription right away.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.classification == "Escalation"
    assert res.handoff is not None
    assert res.active_issue is not None
    assert res.active_issue.status == "Escalated"
    assert len(res.handoff.attempted_steps) >= 2


def test_fact_correction_supersedes_old_memory() -> None:
    svc = SupportAgentService()
    before = svc.get_customer_memories("cust_daniel")
    env_mem = next(m for m in before if m.category == "Environment")

    updated = svc.correct_memory_fact(
        "cust_daniel", env_mem.id, "Uses CloudVault CLI v4.2.3 on Windows 11 Enterprise."
    )

    assert updated.content == "Uses CloudVault CLI v4.2.3 on Windows 11 Enterprise."
    active_ids = {m.id for m in svc.get_customer_memories("cust_daniel", include_superseded=False)}
    assert env_mem.id not in active_ids
    assert updated.id in active_ids


def test_privacy_guardrail_blocks_storing_secrets() -> None:
    svc = SupportAgentService()
    new_conv = svc.start_new_conversation("cust_maya")
    before_count = len(svc.get_customer_memories("cust_maya"))

    res = svc.send_customer_message(
        customer_id="cust_maya",
        conversation_id=new_conv.id,
        user_message="Here is my api_key=sk-secret-123456789 to check my account.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.newly_stored_memories == []
    assert len(svc.get_customer_memories("cust_maya")) == before_count
    assert "blocked storing sensitive" in res.assistant_message.content.lower()


def test_error_simulation_and_demo_reset() -> None:
    svc = SupportAgentService()
    conv = svc.start_new_conversation("cust_maya")

    with pytest.raises(AgentServiceError):
        svc.send_customer_message(
            customer_id="cust_maya",
            conversation_id=conv.id,
            user_message="Hello",
            simulate_error=True,
            simulate_latency_s=0.0,
        )

    svc.reset_demo_data()
    assert len(svc.get_customer_conversations("cust_maya")) == 2
    assert svc.get_ticket("ISS-1042").status == "Open"


def test_streamlit_app_renders_cleanly_without_exceptions() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    assert len(at.chat_input) == 1

    # 1. Send a message in Memory ON mode (Returning upload issue)
    at.chat_input[0].set_value("My large video uploads are still stalling at 60%.").run()
    assert not at.exception
    assert len(at.chat_message) >= 2
    assert at.session_state["last_turn_result"].memory_enabled is True
    assert len(at.session_state["last_turn_result"].retrieved_memories) >= 3
    assert len(at.session_state["last_turn_result"].newly_stored_memories) >= 1

    # 2. Toggle memory OFF, start a New Conversation, and send same prompt (Stateless mode)
    at.sidebar.toggle(key="memory_toggle_widget").set_value(False).run()
    assert not at.exception
    new_conv_btn = next(b for b in at.sidebar.button if b.label == "+ New Conversation")
    new_conv_btn.click().run()
    assert not at.exception
    at.chat_input[0].set_value("Still stalling on 500MB video uploads.").run()
    assert not at.exception
    assert at.session_state["last_turn_result"].memory_enabled is False
    assert at.session_state["last_turn_result"].retrieved_memories == []

    # 3. Trigger simulated backend error and confirm error banner appears without crashing
    at.sidebar.checkbox[0].set_value(True).run()
    at.chat_input[0].set_value("Trigger error check").run()
    assert not at.exception
    assert at.session_state["active_error"] is not None
    assert len(at.error) >= 1

    # 4. Switch to Elena Rostova (pre-seeded escalated ticket)
    at.sidebar.selectbox(key="customer_selector_widget").select("cust_elena").run()
    assert not at.exception
    assert at.session_state["selected_customer_id"] == "cust_elena"

    # 5. Click Reset Demo Data and verify clean reset back to Maya Patel with Memory ON
    reset_btn = next(b for b in at.sidebar.button if b.label == "Reset Demo Data")
    reset_btn.click().run()
    assert not at.exception
    assert at.session_state["selected_customer_id"] == "cust_maya"
    assert at.session_state["memory_enabled"] is True
    assert at.session_state["active_error"] is None

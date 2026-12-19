"""Automated tests for ShopEase SupportAgentService (blank start, no mock data)."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.agent_service import AgentServiceError, SupportAgentService
from src.hindsight_adapter import HindsightCloudAdapter
from src.llm_client import GeminiSupportLLM
from src.models import MemoryItem

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def _make_isolated_service() -> SupportAgentService:
    """Create a blank service with no live network calls for unit testing."""
    return SupportAgentService(
        hindsight_adapter=HindsightCloudAdapter(api_key=""),
        llm_client=GeminiSupportLLM(api_key=""),
    )


def test_starts_completely_empty() -> None:
    svc = _make_isolated_service()
    assert svc.list_customers() == []
    assert svc.list_tickets() == []
    assert svc.list_handoffs() == []


def test_create_customer_and_cross_session_recall() -> None:
    svc = _make_isolated_service()
    customer, conv1 = svc.create_customer(
        display_name="Alex Rivera",
        email="alex@example.com",
        product_name="PulsePods Pro",
        order_id="ORD-1001",
        shipping_context="Austin, TX",
    )

    first = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv1.id,
        user_message="The left earbud on my PulsePods Pro won't pair.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert first.memory_enabled is True
    assert len(first.newly_stored_memories) >= 1

    conv2 = svc.start_new_conversation(customer.id)
    second = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv2.id,
        user_message="My left earbud still won't pair.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert len(second.retrieved_memories) >= 1


def test_stateless_mode_contrast_no_memory_retrieved_or_stored() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(
        display_name="Alex Rivera",
        product_name="PulsePods Pro",
        order_id="ORD-1001",
    )
    before_count = len(svc.get_customer_memories(customer.id))

    res = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="The left earbud on my headphones still won't pair.",
        memory_enabled=False,
        simulate_latency_s=0.0,
    )

    assert res.memory_enabled is False
    assert res.retrieved_memories == []
    assert res.newly_stored_memories == []
    assert len(svc.get_customer_memories(customer.id)) == before_count
    assert "factory reset" in res.assistant_message.content.lower()


def test_resolution_updates_order_and_stores_verified_memory() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(
        display_name="Alex Rivera",
        product_name="PulsePods Pro",
        order_id="ORD-1001",
    )

    res = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Cleaning the pins and running the Bluetooth firmware reset worked!",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.active_issue is not None
    assert res.active_issue.status == "Resolved"
    assert any(m.category == "Verified Resolution" for m in res.newly_stored_memories)
    assert any(s.outcome == "Worked" for s in res.active_issue.resolutions)


def test_escalation_creates_specialist_handoff() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(
        display_name="Alex Rivera",
        product_name="PulsePods Pro",
        order_id="ORD-1001",
    )

    res = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Can you issue an instant refund right now?",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.classification == "Escalation"
    assert res.handoff is not None
    assert res.active_issue is not None
    assert res.active_issue.status == "Escalated"


def test_address_correction_supersedes_old_memory() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(
        display_name="Daniel Test",
        product_name="Coffee Maker",
        order_id="ORD-2001",
    )

    svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="I moved to 123 Oak Street, Seattle, WA 98101.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    before = svc.get_customer_memories(customer.id)
    assert len(before) >= 1
    old_mem = before[0]

    updated = svc.correct_memory_fact(
        customer.id, old_mem.id, "Shipping address on file: 480 Pine Street, Seattle, WA 98101."
    )

    assert updated.content == "Shipping address on file: 480 Pine Street, Seattle, WA 98101."
    active_ids = {m.id for m in svc.get_customer_memories(customer.id, include_superseded=False)}
    assert old_mem.id not in active_ids
    assert updated.id in active_ids


def test_privacy_guardrail_blocks_storing_secrets() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(display_name="Alex Rivera")
    before_count = len(svc.get_customer_memories(customer.id))

    res = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Here is my cvv=999 and card 4111 1111 1111 1111 for the refund.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.newly_stored_memories == []
    assert len(svc.get_customer_memories(customer.id)) == before_count
    assert "did not save" in res.assistant_message.content.lower()


def test_error_simulation_and_clear_session() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(display_name="Alex Rivera")

    with pytest.raises(AgentServiceError):
        svc.send_customer_message(
            customer_id=customer.id,
            conversation_id=conv.id,
            user_message="Hello",
            simulate_error=True,
            simulate_latency_s=0.0,
        )

    svc.reset_demo_data()
    assert svc.list_customers() == []
    assert svc.list_tickets() == []


def test_hindsight_and_gemini_hooks_invoked_when_configured() -> None:
    class FakeHindsight:
        is_configured = True
        last_error = None
        status_label = "Fake Hindsight"

        def __init__(self) -> None:
            self.seeded = 0
            self.recalled = 0
            self.retained: list[str] = []

        def reset_seed_cache(self) -> None:
            self.seeded = 0

        def ensure_seeded(self, customer_id: str, memories: list[MemoryItem]) -> bool:
            self.seeded += len(memories)
            return True

        def recall_memories(
            self, customer_id: str, query: str, issue_id: str | None = None, max_results: int = 5
        ) -> list[MemoryItem]:
            self.recalled += 1
            return [
                MemoryItem(
                    id="HS-1",
                    customer_id=customer_id,
                    category="Failed Fix",
                    content="Factory reset already failed for left earbud.",
                    source="Confirmed result",
                    timestamp="2026-12-18 12:00",
                    issue_id=issue_id,
                    relevance_score=0.95,
                )
            ]

        def retain_memory(self, customer_id: str, memory: MemoryItem) -> bool:
            self.retained.append(memory.content)
            return True

    class FakeLLM:
        is_configured = True
        last_error = None
        status_label = "Fake Gemini"

        def __init__(self) -> None:
            self.calls: list[bool] = []

        def draft_reply(self, *, memory_enabled: bool, **kwargs: object) -> str:
            self.calls.append(memory_enabled)
            return "Gemini grounded reply" if memory_enabled else "Gemini stateless reply"

    hs = FakeHindsight()
    llm = FakeLLM()
    svc = SupportAgentService(hindsight_adapter=hs, llm_client=llm)  # type: ignore[arg-type]
    customer, conv = svc.create_customer(display_name="Alex Rivera", product_name="PulsePods Pro")

    res_on = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Left earbud still won't pair.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert hs.recalled == 1
    assert len(hs.retained) >= 1
    assert res_on.retrieved_memories[0].id == "HS-1"
    assert res_on.assistant_message.content == "Gemini grounded reply"

    res_off = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Left earbud still won't pair.",
        memory_enabled=False,
        simulate_latency_s=0.0,
    )
    assert hs.recalled == 1  # Not called when memory is OFF
    assert res_off.assistant_message.content == "Gemini stateless reply"
    assert llm.calls == [True, False]


def test_streamlit_app_renders_empty_state_cleanly() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    assert at.session_state["selected_customer_id"] is None
    assert len(at.chat_input) == 0  # Blank onboarding state until a customer is created

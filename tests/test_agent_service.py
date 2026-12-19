"""Automated tests for ShopEase SupportAgentService (blank start, no mock data)."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.agent_service import AgentServiceError, SupportAgentService
from src.hindsight_adapter import HindsightCloudAdapter
from src.llm_client import GeminiSupportLLM
from src.models import Customer, MemoryItem, Message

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
    assert "order number" in res.assistant_message.content.lower()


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
            self.history_lengths: list[int] = []

        def draft_reply(
            self,
            *,
            memory_enabled: bool,
            previous_messages: list[Message] | None = None,
            **kwargs: object,
        ) -> str:
            self.calls.append(memory_enabled)
            self.history_lengths.append(len(previous_messages or []))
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
    assert llm.history_lengths == [0, 0]

    res_on_2 = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Can you remind me what we just tried?",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert res_on_2.assistant_message.content == "Gemini grounded reply"
    assert llm.history_lengths[-1] == 4  # 2 prior customer + 2 prior assistant messages


def test_gemini_draft_reply_sends_previous_messages_as_multiturn_contents() -> None:
    captured: list[object] = []

    class FakeModels:
        def generate_content(self, *, model: str, contents: object) -> object:
            captured.append(contents)

            class _Resp:
                text = "Grounded multi-turn reply"

            return _Resp()

    class FakeClient:
        models = FakeModels()

    llm = GeminiSupportLLM(api_key="")
    llm._client = FakeClient()

    customer = Customer(
        id="cust_1",
        display_name="Alex Rivera",
        email="alex@example.com",
        company="ShopEase Plus",
        plan="Plus",
        product_version="PulsePods Pro",
        operating_environment="Austin, TX",
        preferences=[],
        created_at="2026-12-19 10:00",
        avatar_initials="AR",
    )
    history = [
        Message(id="M1", conversation_id="C1", role="customer", content="My left earbud won't pair.", created_at="2026-12-19 10:01"),
        Message(id="M2", conversation_id="C1", role="assistant", content="Have you tried cleaning the pins?", created_at="2026-12-19 10:01"),
        Message(id="M3", conversation_id="C1", role="customer", content="Yes, cleaned them already.", created_at="2026-12-19 10:02"),
    ]

    reply_on = llm.draft_reply(
        user_message="What should I do next?",
        customer=customer,
        classification="Returning Issue",
        memory_enabled=True,
        retrieved_memories=[],
        active_issue=None,
        failed_steps=[],
        previous_messages=history,
        max_history_messages=2,
    )
    assert reply_on == "Grounded multi-turn reply"
    sent_on = captured[0]
    assert isinstance(sent_on, list)
    assert len(sent_on) == 3  # last 2 history msgs + current prompt turn
    assert sent_on[0].role == "model"
    assert sent_on[0].parts[0].text == "Have you tried cleaning the pins?"
    assert sent_on[1].role == "user"
    assert sent_on[1].parts[0].text == "Yes, cleaned them already."
    assert sent_on[2].role == "user"
    assert "What should I do next?" in sent_on[2].parts[0].text

    reply_off = llm.draft_reply(
        user_message="What should I do next?",
        customer=customer,
        classification="Returning Issue",
        memory_enabled=False,
        retrieved_memories=[],
        active_issue=None,
        failed_steps=[],
        previous_messages=history,
    )
    assert reply_off == "Grounded multi-turn reply"
    assert isinstance(captured[1], str)  # Stateless mode never sends history


def test_streamlit_app_renders_empty_state_cleanly() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    assert at.session_state["selected_customer_id"] is None
    assert len(at.chat_input) == 0  # Blank onboarding state until a customer is created


def test_customer_ids_do_not_collide_after_reset() -> None:
    svc = _make_isolated_service()
    c1, _ = svc.create_customer(display_name="Alex Rivera")
    svc.reset_demo_data()
    c2, _ = svc.create_customer(display_name="Alex Rivera")
    assert c1.id != c2.id


def test_llm_extract_durable_fact_saves_fact_and_skips_small_talk() -> None:
    class FakeExtractLLM:
        is_configured = True
        last_error = None
        status_label = "Fake Extract LLM"

        def __init__(self) -> None:
            self.extract_calls: list[str] = []

        def draft_reply(self, **kwargs: object) -> str:
            return "LLM reply"

        def extract_durable_fact(self, user_message: str, customer: Customer) -> str | None:
            self.extract_calls.append(user_message)
            if "thanks" in user_message.lower():
                return None
            return "Customer prefers evening deliveries after 6 PM."

    llm = FakeExtractLLM()
    svc = SupportAgentService(
        hindsight_adapter=HindsightCloudAdapter(api_key=""),
        llm_client=llm,  # type: ignore[arg-type]
    )
    customer, conv = svc.create_customer(display_name="Alex Rivera", product_name="Desk Lamp")

    res_fact = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Please deliver after 6 PM if possible.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert len(res_fact.newly_stored_memories) == 1
    assert res_fact.newly_stored_memories[0].content == "Customer prefers evening deliveries after 6 PM."

    res_smalltalk = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="Thanks!",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert res_smalltalk.newly_stored_memories == []
    assert len(llm.extract_calls) == 2


def test_failed_steps_recorded_from_user_message_and_not_resuggested() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(
        display_name="Maya Test", product_name="PulsePods Pro", order_id="ORD-4821"
    )

    res = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message=(
            "My left earbud is dead. I tried a factory reset and a different USB-C cable. "
            "Neither worked."
        ),
        memory_enabled=True,
        simulate_latency_s=0.0,
    )

    assert res.active_issue is not None
    failed = [s for s in res.active_issue.resolutions if s.outcome == "Failed"]
    assert {s.action for s in failed} == {
        "Factory reset",
        "Charge with a different USB-C cable and wall adapter",
    }
    assert res.active_issue.status != "Resolved"
    fixes = [m for m in res.newly_stored_memories if m.category == "Failed Fix"]
    assert len(fixes) == 2

    # Repeating the report must not duplicate steps or memories.
    again = svc.send_customer_message(
        customer_id=customer.id,
        conversation_id=conv.id,
        user_message="The factory reset didn't work, I told you.",
        memory_enabled=True,
        simulate_latency_s=0.0,
    )
    assert not [m for m in again.newly_stored_memories if m.category == "Failed Fix"]
    assert len([s for s in again.active_issue.resolutions if s.action == "Factory reset"]) == 1


def test_failed_steps_not_recorded_when_memory_off_or_success() -> None:
    svc = _make_isolated_service()
    customer, conv = svc.create_customer(
        display_name="Sam Test", product_name="PulsePods Pro", order_id="ORD-2"
    )
    off = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv.id,
        user_message="The factory reset didn't work.",
        memory_enabled=False, simulate_latency_s=0.0,
    )
    assert off.newly_stored_memories == []
    assert not [s for s in svc.get_ticket("ORD-2").resolutions if s.outcome == "Failed"]

    ok = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv.id,
        user_message="The firmware reset worked!",
        memory_enabled=True, simulate_latency_s=0.0,
    )
    assert not [m for m in ok.newly_stored_memories if m.category == "Failed Fix"]


def test_next_step_comes_from_llm_and_skips_failed_steps() -> None:
    class FakeLLM:
        is_configured = True
        last_error = None
        status_label = "fake"
        seen_failed: list[str] = []
        answers = ["Restart the device", "Clean the charging pins with a dry swab"]

        def draft_reply(self, **kwargs):  # noqa: ANN003
            return None

        def extract_durable_fact(self, *a, **k):  # noqa: ANN002, ANN003
            return None

        def suggest_next_step(self, user_message, customer, active_issue, failed_steps, mems):
            self.seen_failed = [s.action for s in failed_steps]
            return self.answers.pop(0)

    llm = FakeLLM()
    svc = SupportAgentService(
        hindsight_adapter=HindsightCloudAdapter(api_key="", base_url=""),
        llm_client=llm,  # type: ignore[arg-type]
    )
    customer, conv = svc.create_customer(
        display_name="Kai Test", product_name="PulsePods Pro", order_id="ORD-9"
    )
    res = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv.id,
        user_message="Earbud won't pair. I tried a restart and it didn't work.",
        memory_enabled=True, simulate_latency_s=0.0,
    )
    # LLM proposed a repeat of a failed step -> rejected; nothing pending queued.
    assert "Restart / power-cycle the device" in llm.seen_failed
    assert not [s for s in res.active_issue.resolutions if s.outcome == "Pending"]

    res2 = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv.id,
        user_message="Earbud still won't pair.",
        memory_enabled=True, simulate_latency_s=0.0,
    )
    pending = [s.action for s in res2.active_issue.resolutions if s.outcome == "Pending"]
    assert pending == ["Clean the charging pins with a dry swab"]
    assert "Restart" in res2.assistant_message.content  # failed step acknowledged as skipped


def test_luhn_card_detection_ignores_order_numbers() -> None:
    from src.privacy import contains_sensitive

    assert contains_sensitive("my card is 4111 1111 1111 1111")
    assert contains_sensitive("password: hunter2")
    assert not contains_sensitive("order 1234567890123 is late")  # fails Luhn
    assert not contains_sensitive("Order ORD-4821, call 555-123-4567")


def test_fuzzy_dedupe_of_reworded_failed_steps() -> None:
    from src.failed_steps import same_step

    assert same_step("Factory reset", "hard reset of the case")
    assert not same_step("Factory reset", "Clean charging-case gold pins")


def test_gemini_analysis_drives_intent_failed_steps_and_fact() -> None:
    class FakeLLM:
        is_configured = True
        last_error = None
        status_label = "fake"

        def analyze_turn(self, *a, **k):  # noqa: ANN002, ANN003
            return {
                "intent": "Returning Issue",
                "failed_steps": ["Swap the ear tips"],
                "resolved": False,
                "durable_fact": "Prefers doorstep pickup",
            }

        def draft_reply(self, **kwargs):  # noqa: ANN003
            return None

        def suggest_next_step(self, *a, **k):  # noqa: ANN002, ANN003
            return None

    svc = SupportAgentService(
        hindsight_adapter=HindsightCloudAdapter(api_key=""),
        llm_client=FakeLLM(),  # type: ignore[arg-type]
    )
    customer, conv = svc.create_customer(
        display_name="Rin Test", product_name="PulsePods Pro", order_id="ORD-7"
    )
    res = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv.id,
        user_message="the little cushion swap thing was useless for my earbud",
        memory_enabled=True, simulate_latency_s=0.0,
    )
    assert res.classification == "Returning Issue"
    assert any(
        s.action == "Swap the ear tips" and s.outcome == "Failed"
        for s in res.active_issue.resolutions
    )
    assert any(m.category == "Failed Fix" for m in res.newly_stored_memories)

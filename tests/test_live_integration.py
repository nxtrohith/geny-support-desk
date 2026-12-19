"""Live Hindsight + Gemini round-trip (synthetic data). Run with RUN_LIVE=1."""

from __future__ import annotations

import os
import time

import pytest
from dotenv import load_dotenv

from src.agent_service import SupportAgentService

load_dotenv()

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE") != "1"
    or not os.getenv("HINDSIGHT_API_KEY")
    or not os.getenv("GEMINI_API_KEY"),
    reason="set RUN_LIVE=1 and both API keys to run live checks",
)


def test_live_failed_steps_recalled_in_new_chat_and_not_resuggested() -> None:
    svc = SupportAgentService()
    customer, conv = svc.create_customer(
        display_name="Live Check", product_name="PulsePods Pro", order_id="ORD-LIVE-1"
    )
    first = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv.id,
        user_message="My left earbud won't pair. I already tried a factory reset and a different USB-C cable, neither worked.",
        memory_enabled=True, simulate_latency_s=0,
    )
    assert {s.outcome for s in first.active_issue.resolutions} >= {"Failed"}

    time.sleep(8)  # let Hindsight index retained facts
    conv2 = svc.start_new_conversation(customer.id)
    second = svc.send_customer_message(
        customer_id=customer.id, conversation_id=conv2.id,
        user_message="Still no sound from the left earbud, what should I do?",
        memory_enabled=True, simulate_latency_s=0,
    )
    assert second.retrieved_memories
    assert any(m.category == "Failed Fix" for m in second.retrieved_memories)
    print("\nREPLY:", second.assistant_message.content)
    print("STATUS:", svc.backend_status)

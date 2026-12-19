"""Mock AI Shopping Assistant & Persistent Memory Service Layer (ShopEase).

Keep these function signatures and `src.models` return types unchanged when
swapping this mock implementation for a real Hindsight + LLM backend.
"""

from __future__ import annotations

import re
import time
import uuid
from datetime import datetime
from typing import Any, Optional

from dotenv import load_dotenv

from src.hindsight_adapter import HindsightCloudAdapter
from src.failed_steps import detect_failed_steps, same_step, step_key
from src.llm_client import GeminiSupportLLM
from src.models import (
    AgentTurnResult,
    Conversation,
    Customer,
    Handoff,
    Issue,
    MemoryCategory,
    MemoryItem,
    MemorySource,
    Message,
    RequestType,
    ResolutionStep,
    TicketStatus,
)
from src.privacy import SENSITIVE_PATTERNS, contains_sensitive  # noqa: F401


class AgentServiceError(Exception):
    """Raised when the support assistant encounters a recoverable error."""


def build_empty_store() -> dict[str, Any]:
    """Return a completely blank store with zero pre-seeded data."""
    return {
        "customers": {},
        "issues": {},
        "memories": {},
        "conversations": {},
        "handoffs": {},
        "counters": {"cust": 0, "conv": 0, "msg": 0, "mem": 0, "res": 0, "ho": 0, "issue": 0},
    }


class SupportAgentService:
    """Support service backed by Hindsight Cloud + Gemini (starts completely blank)."""

    def __init__(
        self,
        store: Optional[dict[str, Any]] = None,
        hindsight_adapter: Optional[HindsightCloudAdapter] = None,
        llm_client: Optional[GeminiSupportLLM] = None,
    ) -> None:
        load_dotenv()
        self._store: dict[str, Any] = store if store is not None else build_empty_store()
        self._hindsight = hindsight_adapter if hindsight_adapter is not None else HindsightCloudAdapter()
        self._llm = llm_client if llm_client is not None else GeminiSupportLLM()

    @property
    def backend_status(self) -> dict[str, Any]:
        """Lightweight status summary for UI badges."""
        return {
            "hindsight_live": self._hindsight.is_configured and not self._hindsight.last_error,
            "hindsight_configured": self._hindsight.is_configured,
            "hindsight_label": self._hindsight.status_label,
            "hindsight_error": self._hindsight.last_error,
            "llm_live": self._llm.is_configured and not self._llm.last_error,
            "llm_configured": self._llm.is_configured,
            "llm_label": self._llm.status_label,
            "llm_error": self._llm.last_error,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _next_id(self, key: str, prefix: str) -> str:
        next_val = self._store["counters"].get(key, 0) + 1
        self._store["counters"][key] = next_val
        return f"{prefix}-{next_val}"

    @staticmethod
    def _now_str() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M")

    # ------------------------------------------------------------------
    # Demo Reset
    # ------------------------------------------------------------------
    def reset_demo_data(self) -> None:
        """Clear all local customers, chats, orders, memories, and handoffs."""
        self._store = build_empty_store()
        self._hindsight.reset_seed_cache()

    # ------------------------------------------------------------------
    # Shopper & Chat Queries
    # ------------------------------------------------------------------
    def create_customer(
        self,
        display_name: str,
        email: str = "",
        product_name: str = "",
        order_id: str = "",
        shipping_context: str = "",
    ) -> tuple[Customer, Conversation]:
        """Create a real customer profile (and optional order/chat) from user input."""
        clean_name = display_name.strip()
        if not clean_name:
            raise AgentServiceError("Customer name is required.")

        slug = re.sub(r"[^a-z0-9]+", "_", clean_name.lower()).strip("_") or "customer"
        cust_num = self._store["counters"]["cust"] + 1
        self._store["counters"]["cust"] = cust_num
        short_token = uuid.uuid4().hex[:6]
        customer_id = f"cust_{slug}_{cust_num}_{short_token}"
        parts = clean_name.split()
        initials = (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()
        now = self._now_str()

        clean_email = email.strip() or f"{slug}@customer.local"
        clean_product = product_name.strip() or "General Support"
        clean_context = shipping_context.strip() or "Not provided"

        customer = Customer(
            id=customer_id,
            display_name=clean_name,
            email=clean_email,
            company="ShopEase Customer",
            plan="Standard",
            product_version=clean_product,
            operating_environment=clean_context,
            preferences=[],
            created_at=now,
            avatar_initials=initials,
        )
        self._store["customers"][customer_id] = customer
        self._store["memories"][customer_id] = []

        linked_issue_id: Optional[str] = None
        clean_order = order_id.strip()
        if clean_order or product_name.strip():
            issue_id = clean_order or self._next_id("issue", "ORD")
            issue = Issue(
                id=issue_id,
                customer_id=customer_id,
                summary=f"Support request for {clean_product}",
                product_area=clean_product,
                status="Open",
                severity="Medium",
                created_at=now,
                updated_at=now,
                order_id=issue_id,
                item_name=clean_product,
                purchase_date=now[:10],
                return_window_status="Open",
                order_total="—",
                resolutions=[],
            )
            self._store["issues"][issue_id] = issue
            linked_issue_id = issue_id

        conv = self.start_new_conversation(
            customer_id=customer_id,
            issue_id=linked_issue_id,
            title="Chat 1: New Help Chat",
        )
        return customer, conv
    def list_customers(self) -> list[Customer]:
        return list(self._store["customers"].values())

    def get_customer(self, customer_id: str) -> Customer:
        if customer_id not in self._store["customers"]:
            raise AgentServiceError(f"Unknown shopper profile: {customer_id}")
        return self._store["customers"][customer_id]

    def get_customer_conversations(self, customer_id: str) -> list[Conversation]:
        convs = [
            c for c in self._store["conversations"].values() if c.customer_id == customer_id
        ]
        return sorted(convs, key=lambda c: c.updated_at, reverse=True)

    def get_conversation(self, conversation_id: str) -> Conversation:
        if conversation_id not in self._store["conversations"]:
            raise AgentServiceError(f"Chat not found: {conversation_id}")
        return self._store["conversations"][conversation_id]

    def start_new_conversation(
        self, customer_id: str, issue_id: Optional[str] = None, title: Optional[str] = None
    ) -> Conversation:
        """Start a fresh help chat for an existing shopper (great for testing recall)."""
        self.get_customer(customer_id)
        existing_count = len(self.get_customer_conversations(customer_id))
        now = self._now_str()
        conv_id = self._next_id("conv", "CONV")

        linked_issue_id = issue_id
        if linked_issue_id is None:
            open_issues = [
                i
                for i in self.list_tickets(customer_id=customer_id)
                if i.status in ("Open", "Escalated")
            ]
            if open_issues:
                linked_issue_id = open_issues[0].id

        conv = Conversation(
            id=conv_id,
            customer_id=customer_id,
            title=title or f"Chat {existing_count + 1}: New Help Chat",
            status="Active",
            started_at=now,
            updated_at=now,
            issue_id=linked_issue_id,
            messages=[],
        )
        self._store["conversations"][conv_id] = conv
        return conv

    # ------------------------------------------------------------------
    # Memory Queries & Corrections
    # ------------------------------------------------------------------
    def get_customer_memories(
        self, customer_id: str, include_superseded: bool = False
    ) -> list[MemoryItem]:
        items = self._store["memories"].get(customer_id, [])
        if include_superseded:
            return list(items)
        return [m for m in items if not m.superseded]

    def get_memories_by_ids(self, customer_id: str, memory_ids: list[str]) -> list[MemoryItem]:
        id_set = set(memory_ids)
        return [
            m for m in self._store["memories"].get(customer_id, []) if m.id in id_set
        ]

    def correct_memory_fact(
        self, customer_id: str, memory_id: str, corrected_content: str
    ) -> MemoryItem:
        """Replace a stale remembered detail with a shopper-updated fact."""
        cleaned = corrected_content.strip()
        if not cleaned:
            raise AgentServiceError("Updated detail cannot be empty.")

        memories = self._store["memories"].get(customer_id, [])
        target = next((m for m in memories if m.id == memory_id), None)
        if target is None:
            raise AgentServiceError(f"Saved detail not found: {memory_id}")

        target.superseded = True
        updated = MemoryItem(
            id=self._next_id("mem", "MEM"),
            customer_id=customer_id,
            category=target.category,
            content=cleaned,
            source="You shared",
            timestamp=self._now_str(),
            issue_id=target.issue_id,
            relevance_score=0.99,
            superseded=False,
            is_new=True,
        )
        memories.append(updated)
        if self._hindsight.is_configured:
            self._hindsight.retain_memory(customer_id, updated)
        return updated

    # ------------------------------------------------------------------
    # Orders / Requests & Specialist Handoffs
    # ------------------------------------------------------------------
    def list_tickets(
        self, customer_id: Optional[str] = None, status: Optional[TicketStatus] = None
    ) -> list[Issue]:
        tickets = list(self._store["issues"].values())
        if customer_id:
            tickets = [t for t in tickets if t.customer_id == customer_id]
        if status:
            tickets = [t for t in tickets if t.status == status]
        return sorted(tickets, key=lambda t: t.updated_at, reverse=True)

    def get_ticket(self, issue_id: Optional[str]) -> Optional[Issue]:
        if not issue_id:
            return None
        return self._store["issues"].get(issue_id)

    def update_ticket_status(self, issue_id: str, new_status: TicketStatus) -> Issue:
        issue = self.get_ticket(issue_id)
        if issue is None:
            raise AgentServiceError(f"Request not found: {issue_id}")
        issue.status = new_status
        issue.updated_at = self._now_str()
        return issue

    def list_handoffs(self, customer_id: Optional[str] = None) -> list[Handoff]:
        items = list(self._store["handoffs"].values())
        if customer_id:
            items = [h for h in items if h.customer_id == customer_id]
        return sorted(items, key=lambda h: h.created_at, reverse=True)

    def get_handoff_for_issue(self, issue_id: Optional[str]) -> Optional[Handoff]:
        if not issue_id:
            return None
        matches = [h for h in self._store["handoffs"].values() if h.issue_id == issue_id]
        return matches[-1] if matches else None

    def escalate_conversation(
        self, customer_id: str, conversation_id: str, reason: Optional[str] = None
    ) -> Handoff:
        """Create a human specialist handoff brief with full shopper context."""
        customer = self.get_customer(customer_id)
        conv = self.get_conversation(conversation_id)
        issue = self.get_ticket(conv.issue_id)
        now = self._now_str()

        if issue is None:
            issue_id = self._next_id("iss", "ORD")
            issue = Issue(
                id=issue_id,
                customer_id=customer_id,
                summary=conv.title,
                product_area="General Order Help",
                status="Escalated",
                severity="High",
                created_at=now,
                updated_at=now,
                item_name=customer.product_version,
                resolutions=[],
            )
            self._store["issues"][issue_id] = issue
            conv.issue_id = issue_id
        else:
            issue.status = "Escalated"
            issue.updated_at = now

        conv.status = "Escalated"
        conv.updated_at = now

        attempted_lines = [
            f"{step.action} — {step.outcome}"
            + (f" ({step.notes})" if step.notes else "")
            for step in issue.resolutions
        ]
        if not attempted_lines:
            attempted_lines = ["Shopper reached out directly; no troubleshooting steps tried yet."]

        escalation_reason = (
            reason
            or "Request needs a human specialist (refund exception, damaged item claim, or account review)."
        )

        order_label = issue.order_id or issue.id
        handoff = Handoff(
            id=self._next_id("ho", "HO"),
            issue_id=issue.id,
            customer_id=customer_id,
            reason=escalation_reason,
            severity="High" if "refund" in escalation_reason.lower() else issue.severity,
            summary=(
                f"{customer.display_name} needs specialist help with {issue.item_name or customer.product_version} "
                f"(Order {order_label}): {issue.summary}. All prior troubleshooting steps and shopper preferences "
                f"are attached so {customer.display_name.split()[0]} won't have to repeat anything."
            ),
            customer_context=(
                f"{customer.display_name} · {customer.company} · Order {order_label} · "
                f"{customer.operating_environment}"
            ),
            attempted_steps=attempted_lines,
            recommended_next_action=(
                "Skip the steps listed above and send the shopper a direct refund, replacement, or store-credit confirmation."
            ),
            status="Pending Handoff",
            created_at=now,
        )
        self._store["handoffs"][handoff.id] = handoff
        return handoff

    # ------------------------------------------------------------------
    # Core Agent Turn Orchestration (Recall -> Skip Failed -> Reply -> Remember)
    # ------------------------------------------------------------------
    def send_customer_message(
        self,
        customer_id: str,
        conversation_id: str,
        user_message: str,
        memory_enabled: bool = True,
        simulate_error: bool = False,
        simulate_latency_s: float = 0.35,
    ) -> AgentTurnResult:
        started = time.perf_counter()

        cleaned = user_message.strip()
        if not cleaned:
            raise AgentServiceError("Please type a message before sending.")

        if simulate_error:
            if simulate_latency_s > 0:
                time.sleep(min(simulate_latency_s, 0.25))
            raise AgentServiceError(
                "Sorry — we couldn't reach the support assistant right now (simulated error). "
                "Please try again or turn off 'Simulate Error' in Demo Options."
            )

        if simulate_latency_s > 0:
            time.sleep(simulate_latency_s)

        customer = self.get_customer(customer_id)
        conv = self.get_conversation(conversation_id)
        now = self._now_str()

        for mem in self._store["memories"].get(customer_id, []):
            mem.is_new = False

        cust_msg = Message(
            id=self._next_id("msg", "MSG"),
            conversation_id=conversation_id,
            role="customer",
            content=cleaned,
            created_at=now,
        )
        conv.messages.append(cust_msg)
        conv.updated_at = now

        if len(conv.messages) == 1 and "New Help Chat" in conv.title:
            snippet = cleaned[:40] + ("..." if len(cleaned) > 40 else "")
            conv.title = f"Chat: {snippet}"

        has_sensitive = contains_sensitive(cleaned)

        analysis: Optional[dict[str, Any]] = None
        if memory_enabled and not has_sensitive and self._llm.is_configured and hasattr(
            self._llm, "analyze_turn"
        ):
            known_issue = self.get_ticket(conv.issue_id)
            analysis = self._llm.analyze_turn(
                cleaned,
                customer,
                known_issue,
                list(known_issue.resolutions) if known_issue else [],
                conv.messages[:-1],
            )

        classification = (
            analysis["intent"]
            if analysis and analysis.get("intent")
            else self._classify_request(cleaned, customer_id, conv)
        )

        retrieved_memories: list[MemoryItem] = []
        if memory_enabled:
            retrieved_memories = self._retrieve_relevant_memories(
                customer_id=customer_id, query=cleaned, issue_id=conv.issue_id
            )

        active_issue = self.get_ticket(conv.issue_id)
        attempted_steps = list(active_issue.resolutions) if active_issue else []
        newly_stored: list[MemoryItem] = []
        handoff: Optional[Handoff] = self.get_handoff_for_issue(conv.issue_id)

        if not memory_enabled:
            reply_text, handoff = self._generate_stateless_response(
                customer=customer,
                conv=conv,
                user_message=cleaned,
                classification=classification,
                has_sensitive=has_sensitive,
            )
            if self._llm.is_configured and not has_sensitive:
                llm_reply = self._llm.draft_reply(
                    user_message=cleaned,
                    customer=customer,
                    classification=classification,
                    memory_enabled=False,
                    retrieved_memories=[],
                    active_issue=None,
                    failed_steps=[],
                    has_sensitive=False,
                    previous_messages=[],
                )
                if llm_reply:
                    reply_text = llm_reply
        else:
            prev_handoff_id = handoff.id if handoff else None
            reply_text, newly_stored, active_issue, handoff = (
                self._generate_memory_aware_response(
                    customer=customer,
                    conv=conv,
                    user_message=cleaned,
                    classification=classification,
                    retrieved_memories=retrieved_memories,
                    active_issue=active_issue,
                    has_sensitive=has_sensitive,
                    analysis=analysis,
                )
            )
            attempted_steps = list(active_issue.resolutions) if active_issue else []
            if self._llm.is_configured and not has_sensitive:
                failed_steps = [s for s in attempted_steps if s.outcome == "Failed"]
                handoff_created = handoff is not None and handoff.id != prev_handoff_id
                llm_reply = self._llm.draft_reply(
                    user_message=cleaned,
                    customer=customer,
                    classification=classification,
                    memory_enabled=True,
                    retrieved_memories=retrieved_memories,
                    active_issue=active_issue,
                    failed_steps=failed_steps,
                    has_sensitive=False,
                    handoff_created=handoff_created,
                    previous_messages=conv.messages[:-1],
                )
                if llm_reply:
                    reply_text = llm_reply

        assistant_msg = Message(
            id=self._next_id("msg", "MSG"),
            conversation_id=conversation_id,
            role="assistant",
            content=reply_text,
            created_at=self._now_str(),
            classification=classification,
            memory_enabled=memory_enabled,
            retrieved_memory_ids=[m.id for m in retrieved_memories],
            new_memory_ids=[m.id for m in newly_stored],
        )
        conv.messages.append(assistant_msg)
        conv.updated_at = assistant_msg.created_at

        latency_ms = int((time.perf_counter() - started) * 1000)

        return AgentTurnResult(
            assistant_message=assistant_msg,
            classification=classification,
            memory_enabled=memory_enabled,
            retrieved_memories=retrieved_memories,
            newly_stored_memories=newly_stored,
            attempted_steps=attempted_steps,
            active_issue=active_issue,
            handoff=handoff,
            latency_ms=latency_ms,
        )

    # ------------------------------------------------------------------
    # Classification & Retrieval Helpers
    # ------------------------------------------------------------------
    def _classify_request(
        self, text: str, customer_id: str, conv: Conversation
    ) -> RequestType:
        lower = text.lower()
        if any(
            kw in lower
            for kw in (
                "refund",
                "money back",
                "chargeback",
                "speak to a human",
                "human agent",
                "real person",
                "manager",
                "escalat",
                "complaint",
            )
        ):
            return "Escalation"
        if any(kw in lower for kw in ("update on", "status", "any news", "where is", "heard back")):
            return "Status Request"
        if any(
            kw in lower
            for kw in (
                "worked",
                "fixed",
                "solved",
                "paired",
                "no more water",
                "moved to",
                "new address",
                "updated address",
            )
        ):
            return "Follow-up"
        existing_open = [
            i for i in self.list_tickets(customer_id=customer_id) if i.status != "Resolved"
        ]
        if existing_open or len(conv.messages) > 1:
            return "Returning Issue"
        return "New Issue"

    @staticmethod
    def _with_failed_fixes(
        recalled: list[MemoryItem], local: list[MemoryItem], issue_id: Optional[str]
    ) -> list[MemoryItem]:
        """Guarantee failed fixes for this issue are recalled (and listed first)."""
        merged = list(recalled)
        for mem in local:
            if mem.category != "Failed Fix" or mem.superseded:
                continue
            if issue_id and mem.issue_id not in (None, issue_id):
                continue
            if not any(m.id == mem.id or m.content == mem.content for m in merged):
                merged.append(mem)
        merged.sort(key=lambda m: 0 if m.category == "Failed Fix" else 1)
        return merged[:8]

    def _retrieve_relevant_memories(
        self, customer_id: str, query: str, issue_id: Optional[str]
    ) -> list[MemoryItem]:
        all_active = self.get_customer_memories(customer_id, include_superseded=False)

        if self._hindsight.is_configured:
            self._hindsight.ensure_seeded(customer_id, all_active)
            remote = self._hindsight.recall_memories(
                customer_id=customer_id, query=query, issue_id=issue_id, max_results=5
            )
            if remote:
                existing_ids = {m.id for m in self._store["memories"].get(customer_id, [])}
                for item in remote:
                    if item.id not in existing_ids:
                        self._store["memories"].setdefault(customer_id, []).append(item)
                        existing_ids.add(item.id)
                return self._with_failed_fixes(remote, all_active, issue_id)

        query_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))

        scored: list[tuple[float, MemoryItem]] = []
        for mem in all_active:
            mem_tokens = set(re.findall(r"[a-z0-9]+", mem.content.lower()))
            overlap = len(query_tokens & mem_tokens)
            score = 0.56

            if mem.category == "Order & Product":
                score += 0.24
            if mem.category in ("Failed Fix", "Constraint"):
                score += 0.22
            if issue_id and mem.issue_id == issue_id:
                score += 0.14
            if mem.category == "Verified Resolution" and any(
                w in query.lower() for w in ("before", "previous", "wifi", "again", "replace")
            ):
                score += 0.18

            score += min(overlap * 0.06, 0.22)
            score = round(min(score, 0.99), 2)

            if score >= 0.72:
                mem.relevance_score = score
                scored.append((score, mem))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return self._with_failed_fixes([item for _, item in scored[:5]], all_active, issue_id)

    # ------------------------------------------------------------------
    # Stateless Response Generator (Memory OFF Mode)
    # ------------------------------------------------------------------
    def _generate_stateless_response(
        self,
        customer: Customer,
        conv: Conversation,
        user_message: str,
        classification: RequestType,
        has_sensitive: bool,
    ) -> tuple[str, Optional[Handoff]]:
        lower = user_message.lower()

        if has_sensitive:
            return (
                "For your safety, please don't share card numbers, CVVs, or passwords in chat. "
                "Just tell me your order number and how I can help!",
                None,
            )

        if classification == "Escalation":
            return (
                "I can't issue refunds directly without checking your order details. Could you please share "
                "your **order number**, the **item name**, when you bought it, and **what troubleshooting steps "
                "you've already tried**?",
                self.get_handoff_for_issue(conv.issue_id),
            )

        if "replace" in lower or "return" in lower:
            return (
                "I'd be happy to help with a return or replacement! Please share your **order number**, "
                "**shipping address**, and the reason for your return."
            ), None

        if any(kw in lower for kw in ("worked", "fixed", "paired", "no more water")):
            return (
                "Glad to hear that worked! Let me know if you need help with anything else today."
            ), None

        return (
            "Welcome to ShopEase Support! To help you out, could you share your **order number**, "
            "the item you need help with, and what you've already tried?"
        ), None

    # ------------------------------------------------------------------
    # Memory-Aware Response Generator (Memory ON Mode)
    # ------------------------------------------------------------------
    def _add_memory(
        self,
        customer_id: str,
        category: MemoryCategory,
        content: str,
        source: MemorySource,
        issue_id: Optional[str] = None,
    ) -> MemoryItem:
        item = MemoryItem(
            id=self._next_id("mem", "MEM"),
            customer_id=customer_id,
            category=category,
            content=content,
            source=source,
            timestamp=self._now_str(),
            issue_id=issue_id,
            relevance_score=0.96,
            superseded=False,
            is_new=True,
        )
        self._store["memories"].setdefault(customer_id, []).append(item)
        if self._hindsight.is_configured:
            self._hindsight.retain_memory(customer_id, item)
        return item

    def _record_failed_attempts(
        self,
        customer: Customer,
        conv: Conversation,
        detected: list[tuple[str, Optional[str], str]],
        active_issue: Optional[Issue],
    ) -> list[MemoryItem]:
        """Detect troubleshooting steps the shopper says did NOT work and persist them.

        Creates/updates a ``ResolutionStep`` with ``outcome="Failed"`` on the active
        issue and retains a compact ``Failed Fix`` memory per step (deduplicated).
        """
        if not detected:
            return []

        now = self._now_str()
        order_ref = (
            active_issue.order_id or active_issue.id if active_issue else "this order"
        )
        stored: list[MemoryItem] = []
        failed_memories = [
            m
            for m in self._store["memories"].get(customer.id, [])
            if m.category == "Failed Fix" and not m.superseded
        ]

        for action, key, sentence in detected:
            already_known = any(
                action.lower() in m.content.lower()
                or (key is not None and step_key(m.content) == key)
                for m in failed_memories
            )
            if active_issue is not None:
                existing = next(
                    (s for s in active_issue.resolutions if same_step(s.action, action)),
                    None,
                )
                if existing is not None:
                    already_known = already_known or existing.outcome == "Failed"
                    existing.outcome = "Failed"
                    existing.notes = f"Reported by shopper: {sentence[:120]}"
                else:
                    active_issue.resolutions.append(
                        ResolutionStep(
                            id=self._next_id("res", "RES"),
                            issue_id=active_issue.id,
                            action=action,
                            outcome="Failed",
                            confirmed_by=customer.display_name,
                            created_at=now,
                            notes=f"Reported by shopper: {sentence[:120]}",
                        )
                    )
                active_issue.updated_at = now

            if already_known:
                continue
            item = self._add_memory(
                customer_id=customer.id,
                category="Failed Fix",
                content=f"Already tried on {order_ref} and it did NOT work: {action}.",
                source="You shared",
                issue_id=active_issue.id if active_issue else conv.issue_id,
            )
            failed_memories.append(item)
            stored.append(item)
        return stored

    def _generate_memory_aware_response(
        self,
        customer: Customer,
        conv: Conversation,
        user_message: str,
        classification: RequestType,
        retrieved_memories: list[MemoryItem],
        active_issue: Optional[Issue],
        has_sensitive: bool,
        analysis: Optional[dict[str, Any]] = None,
    ) -> tuple[str, list[MemoryItem], Optional[Issue], Optional[Handoff]]:
        failed_memories: list[MemoryItem] = []
        detected: list[tuple[str, Optional[str], str]] = []
        if not has_sensitive:
            detected = list(detect_failed_steps(user_message))
            for label in (analysis or {}).get("failed_steps", []):
                if not contains_sensitive(label) and not any(
                    same_step(label, d[0]) for d in detected
                ):
                    detected.append((label, step_key(label), user_message))
            failed_memories = self._record_failed_attempts(
                customer, conv, detected, active_issue
            )
        reply, new_memories, active_issue, handoff = self._route_memory_response(
            customer=customer,
            conv=conv,
            user_message=user_message,
            classification=classification,
            retrieved_memories=retrieved_memories,
            active_issue=active_issue,
            has_sensitive=has_sensitive,
            reported_failure=bool(detected),
            analysis=analysis,
        )
        return reply, failed_memories + new_memories, active_issue, handoff

    def _route_memory_response(
        self,
        customer: Customer,
        conv: Conversation,
        user_message: str,
        classification: RequestType,
        retrieved_memories: list[MemoryItem],
        active_issue: Optional[Issue],
        has_sensitive: bool,
        reported_failure: bool = False,
        analysis: Optional[dict[str, Any]] = None,
    ) -> tuple[str, list[MemoryItem], Optional[Issue], Optional[Handoff]]:
        lower = user_message.lower()
        first_name = customer.display_name.split()[0]
        now = self._now_str()
        new_memories: list[MemoryItem] = []
        handoff = self.get_handoff_for_issue(conv.issue_id)

        # Privacy guardrail
        if has_sensitive:
            reply = (
                f"Thanks, {first_name} — for your security, I **did not save** any card details or passwords "
                f"to memory. You only ever need to share your order number or describe what happened."
            )
            return reply, new_memories, active_issue, handoff

        # 1. Escalation flow (refund outside window, damaged claim, explicit human request)
        if classification == "Escalation":
            reason = (
                "Shopper requested an instant refund outside standard 30-day window (specialist approval needed)"
                if "refund" in lower or "money back" in lower
                else "Request escalated to a human support specialist"
            )
            handoff = self.escalate_conversation(customer.id, conv.id, reason=reason)
            active_issue = self.get_ticket(conv.issue_id)
            order_ref = active_issue.order_id if active_issue and active_issue.order_id else handoff.issue_id
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Constraint",
                    content=f"Sent Order {order_ref} to a human specialist: {reason}.",
                    source="Order record",
                    issue_id=handoff.issue_id,
                )
            )
            reply = (
                f"I totally understand, {first_name} — nobody wants to keep troubleshooting after buying a product. "
                f"Because this refund needs quick specialist approval (outside the 30-day window), I've **connected "
                f"your request for Order {order_ref} to a human specialist** right away.\n\n"
                f"I attached your order info and the **{len(handoff.attempted_steps)} step(s) you already tried**, "
                f"so you won't have to repeat anything. We'll email you at **{customer.email}** shortly!"
            )
            return reply, new_memories, active_issue, handoff

        # 2. Shipping address update (Contradiction / correction handling)
        addr_match = re.search(r"moved to\s+([^.]+)", user_message, re.IGNORECASE)
        if addr_match or any(w in lower for w in ("new address", "updated address", "changed my address")):
            new_addr = addr_match.group(1).strip() if addr_match else user_message.strip()
            old_addr = customer.operating_environment
            for mem in self._store["memories"].get(customer.id, []):
                if mem.category == "Order & Product" and "address" in mem.content.lower() and not mem.superseded:
                    mem.superseded = True
            customer.operating_environment = new_addr
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Order & Product",
                    content=f"Updated shipping address: {new_addr} (replaced {old_addr}).",
                    source="You shared",
                    issue_id=conv.issue_id,
                )
            )
            reply = (
                f"Got it, {first_name}! I've updated your saved shipping address to **{new_addr}** "
                f"and replaced your old address (**{old_addr}**) so any future replacements go to the right place."
            )
            return reply, new_memories, active_issue, handoff

        # 3. Confirmed Resolution flow
        keyword_resolved = any(
            kw in lower
            for kw in ("worked", "fixed", "resolved", "paired", "no more water", "solved")
        )
        is_resolved = bool(analysis["resolved"]) if analysis is not None else keyword_resolved
        if not reported_failure and is_resolved:
            if active_issue is None:
                open_issues = self.list_tickets(customer_id=customer.id, status="Open")
                if open_issues:
                    active_issue = open_issues[0]
                    conv.issue_id = active_issue.id

            fix_summary = (
                "Cleaned charging-case pins and ran Bluetooth firmware reset"
                if any(w in lower for w in ("pin", "firmware", "earbud", "pair"))
                else "Reseated the silicone valve gasket under the water reservoir"
                if any(w in lower for w in ("gasket", "valve", "water", "coffee"))
                else "Confirmed suggested fix worked"
            )

            if active_issue:
                pending = [s for s in active_issue.resolutions if s.outcome == "Pending"]
                if pending:
                    pending[-1].outcome = "Worked"
                    pending[-1].confirmed_by = customer.display_name
                    pending[-1].notes = f"Confirmed by shopper: {user_message[:120]}"
                else:
                    active_issue.resolutions.append(
                        ResolutionStep(
                            id=self._next_id("res", "RES"),
                            issue_id=active_issue.id,
                            action=fix_summary,
                            outcome="Worked",
                            confirmed_by=customer.display_name,
                            created_at=now,
                            notes=f"Confirmed by shopper: {user_message[:120]}",
                        )
                    )
                active_issue.status = "Resolved"
                active_issue.updated_at = now
                conv.status = "Closed"

                new_memories.append(
                    self._add_memory(
                        customer_id=customer.id,
                        category="Verified Resolution",
                        content=f"Fixed {active_issue.order_id or active_issue.id}: {fix_summary}.",
                        source="Confirmed result",
                        issue_id=active_issue.id,
                    )
                )

            order_ref = active_issue.order_id if active_issue and active_issue.order_id else "your order"
            reply = (
                f"Awesome news, {first_name}! I've marked your request for **Order {order_ref}** as **Resolved** "
                f"and remembered that **{fix_summary.lower()}** did the trick — just in case you ever need it again."
            )
            return reply, new_memories, active_issue, handoff

        # 5. Free replacement request
        if "replace" in lower or "replacement" in lower or "exchange" in lower or "swap" in lower:
            order_ref = active_issue.order_id if active_issue and active_issue.order_id else "your order"
            if active_issue:
                active_issue.resolutions.append(
                    ResolutionStep(
                        id=self._next_id("res", "RES"),
                        issue_id=active_issue.id,
                        action="Prepared free warranty replacement shipment (doorstep pickup)",
                        outcome="Pending",
                        confirmed_by="ShopEase Assistant",
                        created_at=now,
                        notes=f"Replacement queued for {customer.operating_environment}.",
                    )
                )
                active_issue.updated_at = now

            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Preference",
                    content=f"Requested a free warranty replacement for Order {order_ref} instead of further troubleshooting.",
                    source="You shared",
                    issue_id=active_issue.id if active_issue else None,
                )
            )
            reply = (
                f"Of course, {first_name}! Your **{customer.product_version} (Order {order_ref})** is still covered "
                f"under the **1-year warranty**, so a replacement is **completely free**.\n\n"
                f"- **Ship to:** {customer.operating_environment}\n"
                f"- **Return method:** Free doorstep pickup (matches your saved preference!)\n"
                f"- **Estimated arrival:** 2 business days with ShopEase Plus\n\n"
                f"Want me to confirm this replacement order, or would you prefer to speak with a specialist for a refund instead?"
            )
            return reply, new_memories, active_issue, handoff

        # 4. Ongoing product issue: plan the next step in real time, skipping failed ones
        if any(
            w in lower
            for w in ("earbud", "pair", "charge", "headphone", "pulsepods", "leak", "coffee", "water")
        ) or reported_failure:
            failed_steps = [
                s for s in (active_issue.resolutions if active_issue else []) if s.outcome == "Failed"
            ]

            next_step: Optional[str] = None
            if self._llm.is_configured and hasattr(self._llm, "suggest_next_step"):
                candidate = self._llm.suggest_next_step(
                    user_message, customer, active_issue, failed_steps, retrieved_memories
                )
                if (
                    candidate
                    and not any(same_step(candidate, s.action) for s in failed_steps)
                    and not contains_sensitive(candidate)
                ):
                    next_step = candidate

            if next_step and active_issue and not any(
                s.action.lower() == next_step.lower() for s in active_issue.resolutions
            ):
                active_issue.resolutions.append(
                    ResolutionStep(
                        id=self._next_id("res", "RES"),
                        issue_id=active_issue.id,
                        action=next_step,
                        outcome="Pending",
                        confirmed_by="ShopEase Assistant",
                        created_at=now,
                        notes="Suggested after skipping steps that already failed.",
                    )
                )
                active_issue.updated_at = now

            if next_step or failed_steps:
                order_ref = active_issue.order_id if active_issue and active_issue.order_id else "your order"
                if next_step or failed_steps:
                    summary = f"{customer.product_version} issue ongoing on {order_ref}"
                    if failed_steps:
                        summary += "; failed so far: " + ", ".join(s.action for s in failed_steps)
                    if next_step:
                        summary += f"; trying next: {next_step}"
                    new_memories.append(
                        self._add_memory(
                            customer_id=customer.id,
                            category="Issue History",
                            content=summary + ".",
                            source="Support note",
                            issue_id=active_issue.id if active_issue else None,
                        )
                    )

                skipped = (
                    f" I can see you already tried {' and '.join(f'**{s.action}**' for s in failed_steps[:3])}, "
                    f"so we'll **skip** that."
                    if failed_steps
                    else ""
                )
                if next_step:
                    tail = f"\n\nLet's try this next: **{next_step}**."
                else:
                    tail = ""
                reply = (
                    f"Welcome back, {first_name}! I pulled up your **{customer.product_version} (Order {order_ref})**."
                    f"{skipped}{tail}\n\n"
                    f"If that doesn't help, I can set up a **free replacement** or connect you with a **human specialist**."
                )
                return reply, new_memories, active_issue, handoff

        # 7. Existing escalated claim status check / note update
        if handoff is not None and (
            classification == "Status Request"
            or any(w in lower for w in ("photo", "box", "crushed", "claim", "damaged"))
        ):
            order_ref = active_issue.order_id if active_issue and active_issue.order_id else handoff.issue_id
            extra_note = f"Shopper added note ({now}): {user_message[:130]}"
            if extra_note not in handoff.attempted_steps:
                handoff.attempted_steps.append(extra_note)
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Constraint",
                    content=f"Added to Order {order_ref} claim: {user_message[:120]}",
                    source="You shared",
                    issue_id=handoff.issue_id,
                )
            )
            reply = (
                f"I checked your claim for **Order {order_ref} ({customer.product_version})** — it's currently **{handoff.status}** "
                f"with our Claims Specialist team.\n\n"
                f"I've added your latest update directly to your case notes so you won't need to re-send it later. "
                f"We'll email **{customer.email}** as soon as there's an update."
            )
            return reply, new_memories, active_issue, handoff

        # 8. Friendly memory-grounded fallback + LLM durable fact extraction
        failed_list = [
            s.action for s in (active_issue.resolutions if active_issue else []) if s.outcome == "Failed"
        ]
        avoid_line = (
            f" I've noted you already tried: {', '.join(failed_list)}."
            if failed_list
            else ""
        )
        extracted_fact: Optional[str] = None
        use_llm_extract = self._llm.is_configured and hasattr(self._llm, "extract_durable_fact")
        if analysis is not None:
            candidate = analysis.get("durable_fact")
            if candidate and not contains_sensitive(candidate):
                extracted_fact = candidate
        elif use_llm_extract:
            candidate = self._llm.extract_durable_fact(user_message, customer)
            if candidate and not contains_sensitive(candidate):
                extracted_fact = candidate
        else:
            extracted_fact = f"Shopper asked: {user_message[:130]}"

        if extracted_fact:
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Issue History",
                    content=extracted_fact,
                    source="You shared",
                    issue_id=active_issue.id if active_issue else None,
                )
            )
        reply = (
            f"Got it, {first_name}! I have your **{customer.product_version}** order on file.{avoid_line}\n\n"
            f"Would you like me to walk through one more quick fix, start a **free replacement**, or connect you "
            f"with a **human specialist**?"
        )
        return reply, new_memories, active_issue, handoff

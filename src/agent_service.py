"""Mock AI Support Agent & Hindsight Memory Service Layer.

This module exposes the Python functions that the Streamlit frontend calls.
To connect the real Hindsight + LLM backend later, keep the function signatures
and return types (`src.models`) unchanged and replace the internal mock logic
with Hindsight recall/retain calls + LLM workflow orchestration.
"""

from __future__ import annotations

import re
import time
from datetime import datetime
from typing import Any, Optional

from src.mock_data import build_initial_store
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


class AgentServiceError(Exception):
    """Raised when the agent or memory backend encounters a recoverable error."""


SENSITIVE_PATTERNS = [
    re.compile(r"\b(?:\d[ -]*?){13,16}\b"),  # Payment card-like digits
    re.compile(r"(?i)(?:password|passwd|api[_-]?key|secret[_-]?token)\s*[:=]\s*\S+"),
]


class SupportAgentService:
    """Stateful mock service representing the AI Support Agent + Hindsight memory store."""

    def __init__(self, store: Optional[dict[str, Any]] = None) -> None:
        self._store: dict[str, Any] = store if store is not None else build_initial_store()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _next_id(self, key: str, prefix: str) -> str:
        self._store["counters"][key] += 1
        return f"{prefix}-{self._store['counters'][key]}"

    @staticmethod
    def _now_str() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M")

    # ------------------------------------------------------------------
    # Demo Reset
    # ------------------------------------------------------------------
    def reset_demo_data(self) -> None:
        """Restore all customers, conversations, tickets, memories, and handoffs."""
        self._store = build_initial_store()

    # ------------------------------------------------------------------
    # Customer & Conversation Queries
    # ------------------------------------------------------------------
    def list_customers(self) -> list[Customer]:
        return list(self._store["customers"].values())

    def get_customer(self, customer_id: str) -> Customer:
        if customer_id not in self._store["customers"]:
            raise AgentServiceError(f"Unknown customer profile: {customer_id}")
        return self._store["customers"][customer_id]

    def get_customer_conversations(self, customer_id: str) -> list[Conversation]:
        convs = [
            c for c in self._store["conversations"].values() if c.customer_id == customer_id
        ]
        return sorted(convs, key=lambda c: c.updated_at, reverse=True)

    def get_conversation(self, conversation_id: str) -> Conversation:
        if conversation_id not in self._store["conversations"]:
            raise AgentServiceError(f"Conversation not found: {conversation_id}")
        return self._store["conversations"][conversation_id]

    def start_new_conversation(
        self, customer_id: str, issue_id: Optional[str] = None, title: Optional[str] = None
    ) -> Conversation:
        """Start a fresh support session for an existing customer (tests cross-session memory)."""
        self.get_customer(customer_id)
        existing_count = len(self.get_customer_conversations(customer_id))
        now = self._now_str()
        conv_id = self._next_id("conv", "CONV")

        # Link to the customer's latest open/escalated issue if none explicitly provided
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
            title=title or f"Session {existing_count + 1}: New Support Chat",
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
            m
            for m in self._store["memories"].get(customer_id, [])
            if m.id in id_set
        ]

    def correct_memory_fact(
        self, customer_id: str, memory_id: str, corrected_content: str
    ) -> MemoryItem:
        """Supersede an inaccurate or stale memory with a customer-corrected fact."""
        cleaned = corrected_content.strip()
        if not cleaned:
            raise AgentServiceError("Corrected memory fact cannot be empty.")

        memories = self._store["memories"].get(customer_id, [])
        target = next((m for m in memories if m.id == memory_id), None)
        if target is None:
            raise AgentServiceError(f"Memory item not found: {memory_id}")

        target.superseded = True
        updated = MemoryItem(
            id=self._next_id("mem", "MEM"),
            customer_id=customer_id,
            category=target.category,
            content=cleaned,
            source="Customer Statement",
            timestamp=self._now_str(),
            issue_id=target.issue_id,
            relevance_score=0.99,
            superseded=False,
            is_new=True,
        )
        memories.append(updated)
        return updated

    # ------------------------------------------------------------------
    # Tickets & Handoffs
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
            raise AgentServiceError(f"Ticket not found: {issue_id}")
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
        """Manually or automatically create a human escalation summary for an issue."""
        customer = self.get_customer(customer_id)
        conv = self.get_conversation(conversation_id)
        issue = self.get_ticket(conv.issue_id)
        now = self._now_str()

        if issue is None:
            issue_id = self._next_id("iss", "ISS")
            issue = Issue(
                id=issue_id,
                customer_id=customer_id,
                summary=conv.title,
                product_area="General Support",
                status="Escalated",
                severity="High",
                created_at=now,
                updated_at=now,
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
            attempted_lines = ["Initial intake captured; no automated fix attempted yet."]

        escalation_reason = (
            reason
            or "Issue requires human specialist review, account action, or deeper engineering escalation."
        )

        handoff = Handoff(
            id=self._next_id("ho", "HO"),
            issue_id=issue.id,
            customer_id=customer_id,
            reason=escalation_reason,
            severity="Critical" if "refund" in escalation_reason.lower() or "lock" in escalation_reason.lower() else issue.severity,
            summary=(
                f"Escalated ticket {issue.id} ({issue.summary}) for {customer.display_name} "
                f"at {customer.company}. Relevant environment, prior troubleshooting outcomes, "
                f"and customer constraints have been attached so the customer does not have to repeat context."
            ),
            customer_context=(
                f"{customer.display_name} · {customer.plan} ({customer.company}) · "
                f"{customer.product_version} on {customer.operating_environment}"
            ),
            attempted_steps=attempted_lines,
            recommended_next_action=(
                "Review failed troubleshooting steps below, avoid repeating them, and take "
                "authorized specialist action (billing override or engineering trace) with confirmation to customer."
            ),
            status="Pending Handoff",
            created_at=now,
        )
        self._store["handoffs"][handoff.id] = handoff
        return handoff

    # ------------------------------------------------------------------
    # Core Agent Turn Orchestration (Recall -> Reason -> Respond -> Retain)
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
        """Process an incoming customer message through the support agent workflow.

        Workflow stages (mirrors PDF Section 5):
        1. Validate input & identify customer / active conversation
        2. Classify request (New Issue, Returning Issue, Follow-up, Status Request, Escalation)
        3. Retrieve relevant Hindsight memories (skipped when `memory_enabled=False`)
        4. Generate grounded response (avoiding previously failed steps when memory is enabled)
        5. Trigger human handoff if high-risk/sensitive/unresolved
        6. Extract durable facts/outcomes & store new memories (skipped when `memory_enabled=False`)
        """
        started = time.perf_counter()

        cleaned = user_message.strip()
        if not cleaned:
            raise AgentServiceError("Please enter a customer message before sending.")

        if simulate_error:
            if simulate_latency_s > 0:
                time.sleep(min(simulate_latency_s, 0.25))
            raise AgentServiceError(
                "Simulated Hindsight / LLM service timeout (HTTP 503). "
                "Retry the request or toggle off 'Simulate Backend Error' in the sidebar."
            )

        if simulate_latency_s > 0:
            time.sleep(simulate_latency_s)

        customer = self.get_customer(customer_id)
        conv = self.get_conversation(conversation_id)
        now = self._now_str()

        # Clear previous 'is_new' flags for this customer so newly stored memories stand out cleanly
        for mem in self._store["memories"].get(customer_id, []):
            mem.is_new = False

        # Append customer message
        cust_msg = Message(
            id=self._next_id("msg", "MSG"),
            conversation_id=conversation_id,
            role="customer",
            content=cleaned,
            created_at=now,
        )
        conv.messages.append(cust_msg)
        conv.updated_at = now

        # Update generic conversation title on first customer turn
        if len(conv.messages) == 1 and "New Support Chat" in conv.title:
            snippet = cleaned[:44] + ("..." if len(cleaned) > 44 else "")
            conv.title = f"Session: {snippet}"

        # Safety / privacy redaction check
        has_sensitive = any(pat.search(cleaned) for pat in SENSITIVE_PATTERNS)

        # Classify request
        classification = self._classify_request(cleaned, customer_id, conv)

        # Retrieve relevant memories (only when memory_enabled is True)
        retrieved_memories: list[MemoryItem] = []
        if memory_enabled:
            retrieved_memories = self._retrieve_relevant_memories(
                customer_id=customer_id, query=cleaned, issue_id=conv.issue_id
            )

        active_issue = self.get_ticket(conv.issue_id)
        attempted_steps = list(active_issue.resolutions) if active_issue else []
        newly_stored: list[MemoryItem] = []
        handoff: Optional[Handoff] = self.get_handoff_for_issue(conv.issue_id)

        # Generate response & perform state/memory updates
        if not memory_enabled:
            reply_text, handoff = self._generate_stateless_response(
                customer=customer,
                conv=conv,
                user_message=cleaned,
                classification=classification,
                has_sensitive=has_sensitive,
            )
        else:
            reply_text, newly_stored, active_issue, handoff = (
                self._generate_memory_aware_response(
                    customer=customer,
                    conv=conv,
                    user_message=cleaned,
                    classification=classification,
                    retrieved_memories=retrieved_memories,
                    active_issue=active_issue,
                    has_sensitive=has_sensitive,
                )
            )
            attempted_steps = list(active_issue.resolutions) if active_issue else []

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
                "chargeback",
                "cancel my",
                "speak to a human",
                "human agent",
                "manager",
                "escalat",
                "unlock",
                "legal",
            )
        ):
            return "Escalation"
        if any(kw in lower for kw in ("update on", "status", "any news", "eta")):
            return "Status Request"
        if any(
            kw in lower
            for kw in (
                "worked",
                "fixed",
                "solved",
                "finished cleanly",
                "returning 202",
                "upgraded",
                "actually on",
            )
        ):
            return "Follow-up"
        existing_open = [
            i for i in self.list_tickets(customer_id=customer_id) if i.status != "Resolved"
        ]
        if existing_open or len(conv.messages) > 1:
            return "Returning Issue"
        return "New Issue"

    def _retrieve_relevant_memories(
        self, customer_id: str, query: str, issue_id: Optional[str]
    ) -> list[MemoryItem]:
        """Score and retrieve only relevant memories for the active customer."""
        all_active = self.get_customer_memories(customer_id, include_superseded=False)
        query_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))

        scored: list[tuple[float, MemoryItem]] = []
        for mem in all_active:
            mem_tokens = set(re.findall(r"[a-z0-9]+", mem.content.lower()))
            overlap = len(query_tokens & mem_tokens)
            score = 0.55

            # Boost environment, failed fixes, and matching issue memories
            if mem.category == "Environment":
                score += 0.25
            if mem.category in ("Failed Fix", "Constraint"):
                score += 0.22
            if issue_id and mem.issue_id == issue_id:
                score += 0.15
            if mem.category == "Verified Resolution" and any(
                w in query.lower() for w in ("related", "export", "sso", "previous", "before")
            ):
                score += 0.20

            score += min(overlap * 0.06, 0.24)
            score = round(min(score, 0.99), 2)

            if score >= 0.72:
                mem.relevance_score = score
                scored.append((score, mem))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in scored[:5]]

    # ------------------------------------------------------------------
    # Stateless Response Generator (Memory Disabled Mode)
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
                "For your security, please do not share passwords, API keys, or payment card numbers in chat. "
                "Could you describe the issue you are seeing along with your app version and operating system?",
                None,
            )

        if classification == "Escalation":
            return (
                "I cannot process refunds or billing overrides directly. Before I forward this to our billing team, "
                "could you please provide your account email, plan tier, invoice number, and any troubleshooting "
                "steps you have already tried?",
                self.get_handoff_for_issue(conv.issue_id),
            )

        if "upload" in lower or "stall" in lower or "video" in lower:
            return (
                "I'm sorry to hear your uploads are stalling! To help troubleshoot, could you let me know:\n"
                "1. Which version of CloudVault and operating system you are using?\n"
                "2. Have you tried **clearing your local upload cache** and restarting the app?\n"
                "3. Are you connected to a VPN? Try **disabling your VPN** and retrying the upload."
            ), None

        if "webhook" in lower or "timeout" in lower:
            return (
                "Webhook timeouts are often caused by configuration or signature mismatches. "
                "Could you confirm which region your workspace is in, and try **rotating your HMAC webhook signing secret** first?"
            ), None

        if "export" in lower or "freeze" in lower or "hanging" in lower:
            return (
                "To investigate the batch export issue, please share your OS version, CloudVault app version, "
                "file sizes, and whether you've experienced any other transfer issues recently."
            ), None

        if any(kw in lower for kw in ("worked", "fixed", "finished cleanly", "returning 202")):
            return (
                "Glad to hear that worked! Let me know if you run into any other questions today."
            ), None

        return (
            "Thanks for reaching out to CloudVault Support! To get started, could you share your product version, "
            "operating system, and what troubleshooting steps you've already tried?"
        ), None

    # ------------------------------------------------------------------
    # Memory-Aware Response Generator (Hindsight Enabled Mode)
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
        return item

    def _generate_memory_aware_response(
        self,
        customer: Customer,
        conv: Conversation,
        user_message: str,
        classification: RequestType,
        retrieved_memories: list[MemoryItem],
        active_issue: Optional[Issue],
        has_sensitive: bool,
    ) -> tuple[str, list[MemoryItem], Optional[Issue], Optional[Handoff]]:
        lower = user_message.lower()
        now = self._now_str()
        new_memories: list[MemoryItem] = []
        handoff = self.get_handoff_for_issue(conv.issue_id)

        # Privacy guardrail
        if has_sensitive:
            reply = (
                f"Thanks, {customer.display_name.split()[0]} — for your safety, I've **blocked storing sensitive "
                "credentials/payment details** in Hindsight memory. Please share only non-sensitive error codes or "
                "invoice numbers so we can continue securely."
            )
            return reply, new_memories, active_issue, handoff

        # 1. Escalation flow (refunds, account locks, explicit human handoff)
        if classification == "Escalation":
            reason = (
                "Customer requested billing refund / account override (requires human approval)"
                if any(w in lower for w in ("refund", "billing", "invoice", "charge"))
                else "High-impact or unresolved request escalated to human specialist"
            )
            handoff = self.escalate_conversation(customer.id, conv.id, reason=reason)
            active_issue = self.get_ticket(conv.issue_id)
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Constraint",
                    content=f"Escalated {handoff.issue_id} to human specialist: {reason}.",
                    source="System Data",
                    issue_id=handoff.issue_id,
                )
            )
            reply = (
                f"I hear your frustration, {customer.display_name.split()[0]}. Because refunds and billing overrides "
                f"require human approval, I've **escalated ticket {handoff.issue_id}** right away.\n\n"
                f"I attached your full context (**{customer.product_version}** on **{customer.operating_environment}**) "
                f"and the {len(handoff.attempted_steps)} troubleshooting step(s) you've already tried to the **Human "
                f"Escalation Summary** so our specialist can take action immediately without asking you to repeat anything."
            )
            return reply, new_memories, active_issue, handoff

        # 2. Environment / version correction (Contradiction handling)
        version_match = re.search(r"v\d+\.\d+(?:\.\d+)?", user_message, re.IGNORECASE)
        if any(w in lower for w in ("upgraded", "switched to", "actually on", "updated to")) and version_match:
            new_ver = version_match.group(0).lower()
            old_ver = customer.product_version
            # Supersede stale Environment memory
            for mem in self._store["memories"].get(customer.id, []):
                if mem.category == "Environment" and not mem.superseded:
                    mem.superseded = True
            customer.product_version = re.sub(r"v\d+\.\d+(?:\.\d+)?", new_ver, customer.product_version)
            if new_ver not in customer.product_version:
                customer.product_version = f"{customer.product_version} ({new_ver})"
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Environment",
                    content=(
                        f"Updated environment: now running {customer.product_version} on "
                        f"{customer.operating_environment} (superseded {old_ver})."
                    ),
                    source="Customer Statement",
                    issue_id=conv.issue_id,
                )
            )
            reply = (
                f"Thanks for the update, {customer.display_name.split()[0]}! I've updated your Hindsight profile "
                f"from **{old_ver}** to **{customer.product_version}** and superseded the older version record so "
                f"future diagnostics use your current build."
            )
            return reply, new_memories, active_issue, handoff

        # 3. Confirmed Resolution flow
        if any(
            kw in lower
            for kw in ("worked", "fixed", "resolved", "finished cleanly", "returning 202", "solved")
        ):
            if active_issue is None:
                open_issues = self.list_tickets(customer_id=customer.id, status="Open")
                if open_issues:
                    active_issue = open_issues[0]
                    conv.issue_id = active_issue.id

            fix_summary = (
                "Enabled Chunked Transfer Mode and disabled HTTP/3 transport"
                if "chunk" in lower or "http" in lower or customer.id == "cust_maya"
                else "Switched webhook consumer to asynchronous 202 acknowledgment"
                if "webhook" in lower or "202" in lower or customer.id == "cust_daniel"
                else "Applied recommended troubleshooting resolution"
            )

            if active_issue:
                # Mark pending step as Worked or append a new Worked step
                pending = [s for s in active_issue.resolutions if s.outcome == "Pending"]
                if pending:
                    pending[-1].outcome = "Worked"
                    pending[-1].confirmed_by = customer.display_name
                    pending[-1].notes = f"Customer confirmed: {user_message[:120]}"
                else:
                    active_issue.resolutions.append(
                        ResolutionStep(
                            id=self._next_id("res", "RES"),
                            issue_id=active_issue.id,
                            action=fix_summary,
                            outcome="Worked",
                            confirmed_by=customer.display_name,
                            created_at=now,
                            notes=f"Customer confirmed: {user_message[:120]}",
                        )
                    )
                active_issue.status = "Resolved"
                active_issue.updated_at = now
                conv.status = "Closed"

                new_memories.append(
                    self._add_memory(
                        customer_id=customer.id,
                        category="Verified Resolution",
                        content=f"Confirmed fix for {active_issue.id}: {fix_summary} resolved the issue.",
                        source="Confirmed Outcome",
                        issue_id=active_issue.id,
                    )
                )

            issue_ref = active_issue.id if active_issue else "your ticket"
            reply = (
                f"That's great news, {customer.display_name.split()[0]}! I've marked **{issue_ref}** as **Resolved** "
                f"and stored the confirmed fix (**{fix_summary}**) in Hindsight so we can reference it immediately "
                f"if a related issue ever comes up."
            )
            return reply, new_memories, active_issue, handoff

        # 4. Returning upload issue (Maya's flagship Interaction 2)
        if "upload" in lower or "stall" in lower or "60%" in lower:
            failed_steps = [
                s.action for s in (active_issue.resolutions if active_issue else []) if s.outcome == "Failed"
            ]
            skipped_str = (
                " and ".join(f"**{s}**" for s in failed_steps[:2])
                if failed_steps
                else "earlier cache/network checks"
            )
            if active_issue:
                already_has_chunked = any(
                    "chunked" in s.action.lower() for s in active_issue.resolutions
                )
                if not already_has_chunked:
                    active_issue.resolutions.append(
                        ResolutionStep(
                            id=self._next_id("res", "RES"),
                            issue_id=active_issue.id,
                            action="Enable Chunked Transfer Mode (64MB chunks) and disable HTTP/3 in Desktop v4.2.1",
                            outcome="Pending",
                            confirmed_by="AI Support Agent",
                            created_at=now,
                            notes="Recommended after skipping previously failed cache-clear and VPN steps.",
                        )
                    )
                    active_issue.updated_at = now

            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Issue History",
                    content="Returned for persistent >500MB upload stall; moving to Chunked Transfer + HTTP/3 toggle diagnostic.",
                    source="Agent Inference",
                    issue_id=active_issue.id if active_issue else None,
                )
            )

            reply = (
                f"Welcome back, {customer.display_name.split()[0]}. I remember you're on **{customer.product_version}** "
                f"({customer.operating_environment}) and that we already ruled out {skipped_str} — so we'll skip both.\n\n"
                f"On macOS 14.5 with v4.2.1, >500MB stalls at ~60% are commonly triggered by an HTTP/3 QUIC stream reset:\n"
                f"1. Open **Preferences -> Network -> Advanced**.\n"
                f"2. Toggle **Chunked Transfer Mode (64MB)** **ON** and turn **Use HTTP/3 (QUIC)** **OFF**.\n"
                f"3. Retry one 500MB+ upload and let me know if it completes (or share any error code in `upload.log`)."
            )
            return reply, new_memories, active_issue, handoff

        # 5. Related issue (Maya's Interaction 3: batch export freezing)
        if "export" in lower or "hanging" in lower or "freeze" in lower:
            # Create a new related issue linked to the customer
            new_issue_id = self._next_id("iss", "ISS")
            related_issue = Issue(
                id=new_issue_id,
                customer_id=customer.id,
                summary="Batch export to shared folders hangs on macOS 14.5 Desktop v4.2.1",
                product_area="Desktop Export & Sync",
                status="Open",
                severity="Medium",
                created_at=now,
                updated_at=now,
                resolutions=[
                    ResolutionStep(
                        id=self._next_id("res", "RES"),
                        issue_id=new_issue_id,
                        action="Verify concurrent export worker limit (set max parallel exports to 2)",
                        outcome="Pending",
                        confirmed_by="AI Support Agent",
                        created_at=now,
                        notes="Checking if same large-file transport bottleneck applies to shared folder exports.",
                    )
                ],
            )
            self._store["issues"][new_issue_id] = related_issue
            conv.issue_id = new_issue_id
            active_issue = related_issue

            has_verified_upload_fix = any(
                m.category == "Verified Resolution" for m in retrieved_memories
            )
            prior_ref = (
                "since disabling HTTP/3 + enabling Chunked Transfer resolved your large upload stall on **ISS-1042**, "
                if has_verified_upload_fix
                else "given your ongoing large-file transfer issue (**ISS-1042**) on **CloudVault Desktop v4.2.1 / macOS 14.5**, "
            )

            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Issue History",
                    content=f"Reported related batch export hang to shared folders ({new_issue_id}) on macOS 14.5.",
                    source="Customer Statement",
                    issue_id=new_issue_id,
                )
            )

            reply = (
                f"Good catch checking if these are connected, {customer.display_name.split()[0]}. "
                f"I opened **{new_issue_id}** — {prior_ref}let's verify whether the same conditions apply here:\n"
                f"1. Are the batch exports also **>500MB 4K files** going to an external shared folder?\n"
                f"2. Under **Preferences -> Export**, try setting **Max Parallel Exports** to `2` so the shared-folder "
                f"queue doesn't saturate the transport worker.\n\n"
                f"If it still hangs with parallel exports set to 2, I can escalate **{new_issue_id}** with your full macOS diagnostic trail."
            )
            return reply, new_memories, active_issue, handoff

        # 6. Webhook timeout follow-up (Daniel's flow)
        if "webhook" in lower or "timeout" in lower or "eu-west" in lower:
            if active_issue:
                if not any("async" in s.action.lower() for s in active_issue.resolutions):
                    active_issue.resolutions.append(
                        ResolutionStep(
                            id=self._next_id("res", "RES"),
                            issue_id=active_issue.id,
                            action="Return immediate HTTP 202 Accepted and process webhook payload asynchronously",
                            outcome="Pending",
                            confirmed_by="AI Support Agent",
                            created_at=now,
                            notes="Skipped HMAC key rotation since RES-210 already confirmed signatures match.",
                        )
                    )
                    active_issue.updated_at = now
            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Issue History",
                    content="EU-West production webhooks continue timing out at 10s; advised async HTTP 202 acknowledgment.",
                    source="Agent Inference",
                    issue_id=active_issue.id if active_issue else None,
                )
            )
            reply = (
                f"Got it, {customer.display_name.split()[0]}. I recall your **EU-West Enterprise tenant** "
                f"(**{customer.product_version}**) and that we already ruled out the **HMAC signing secret** on **ISS-1048**.\n\n"
                f"Because CloudVault enforces a strict 10-second delivery SLA on EU-West webhooks:\n"
                f"1. Have your receiver return **HTTP 202 Accepted** immediately upon enqueuing the event.\n"
                f"2. Move downstream asset indexing to a background worker.\n\n"
                f"Let me know if events start clearing with HTTP 202, or share a sample `X-CloudVault-Delivery-ID` if timeouts persist."
            )
            return reply, new_memories, active_issue, handoff

        # 7. Escalation status check / urgent context addition (Elena's flow)
        if handoff is not None and (
            classification == "Status Request"
            or any(w in lower for w in ("board", "urgent", "invoice", "access", "workspace", "hours"))
        ):
            extra_note = f"Customer urgent update ({now}): {user_message[:140]}"
            if extra_note not in handoff.attempted_steps:
                handoff.attempted_steps.append(extra_note)
            handoff.severity = "Critical"

            new_memories.append(
                self._add_memory(
                    customer_id=customer.id,
                    category="Constraint",
                    content=f"Urgent escalation context added to {handoff.id}: {user_message[:120]}",
                    source="Customer Statement",
                    issue_id=handoff.issue_id,
                )
            )

            reply = (
                f"I see your escalated ticket **{handoff.issue_id}** (Handoff **{handoff.id}**, Status: **{handoff.status}**) "
                f"for **Meridian Architecture** is flagged **Critical**.\n\n"
                f"I've appended your latest note directly to the **Human Escalation Summary** alongside invoice **#CV-9914** "
                f"and your earlier failed iOS license refresh, so the assigned billing specialist sees your deadline immediately."
            )
            return reply, new_memories, active_issue, handoff

        # 8. General memory-grounded fallback for any custom prompt
        env_snippet = f"**{customer.product_version}** on **{customer.operating_environment}**"
        failed_list = [
            s.action for s in (active_issue.resolutions if active_issue else []) if s.outcome == "Failed"
        ]
        avoid_line = (
            f" I've noted we already tried and ruled out: {', '.join(failed_list)}."
            if failed_list
            else ""
        )
        new_memories.append(
            self._add_memory(
                customer_id=customer.id,
                category="Issue History",
                content=f"Customer reported: {user_message[:130]}",
                source="Customer Statement",
                issue_id=active_issue.id if active_issue else None,
            )
        )
        reply = (
            f"Thanks for the details, {customer.display_name.split()[0]}. I have your environment on file "
            f"({env_snippet}).{avoid_line}\n\n"
            f"To narrow this down without repeating earlier steps, could you confirm whether this happens consistently "
            f"across all projects or only on a specific workspace/file, and share any error code shown?"
        )
        return reply, new_memories, active_issue, handoff


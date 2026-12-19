"""Typed data models for ShopEase Support (Geny Support Desk prototype).

Clean dataclasses define the contract between the Streamlit UI and the
AI agent / persistent memory service layer so the mock backend can be
swapped for a real Hindsight + LLM backend without rewriting UI code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

TicketStatus = Literal["Open", "Resolved", "Escalated"]
TicketSeverity = Literal["Low", "Medium", "High", "Critical"]
StepOutcome = Literal["Failed", "Worked", "Pending"]
MemoryCategory = Literal[
    "Order & Product",
    "Preference",
    "Issue History",
    "Failed Fix",
    "Verified Resolution",
    "Constraint",
]
MemorySource = Literal["You shared", "Confirmed result", "Order record", "Support note"]
RequestType = Literal["New Issue", "Returning Issue", "Follow-up", "Status Request", "Escalation"]
HandoffStatus = Literal["Pending Handoff", "Assigned", "Resolved"]


@dataclass
class Customer:
    id: str
    display_name: str
    email: str
    company: str  # Membership tier label (e.g., "ShopEase Plus Member")
    plan: str  # Primary order summary or membership status
    product_version: str  # Recent product / model name
    operating_environment: str  # Shipping city / device context
    preferences: list[str]
    created_at: str
    avatar_initials: str


@dataclass
class MemoryItem:
    id: str
    customer_id: str
    category: MemoryCategory
    content: str
    source: MemorySource
    timestamp: str
    issue_id: Optional[str] = None
    relevance_score: float = 0.92
    superseded: bool = False
    is_new: bool = False


@dataclass
class ResolutionStep:
    id: str
    issue_id: str
    action: str
    outcome: StepOutcome
    confirmed_by: str
    created_at: str
    notes: str = ""


@dataclass
class Issue:
    id: str
    customer_id: str
    summary: str
    product_area: str
    status: TicketStatus
    severity: TicketSeverity
    created_at: str
    updated_at: str
    order_id: str = ""
    item_name: str = ""
    purchase_date: str = ""
    return_window_status: str = ""
    order_total: str = ""
    resolutions: list[ResolutionStep] = field(default_factory=list)


@dataclass
class Handoff:
    id: str
    issue_id: str
    customer_id: str
    reason: str
    severity: TicketSeverity
    summary: str
    customer_context: str
    attempted_steps: list[str]
    recommended_next_action: str
    status: HandoffStatus
    created_at: str


@dataclass
class Message:
    id: str
    conversation_id: str
    role: Literal["customer", "assistant"]
    content: str
    created_at: str
    classification: Optional[RequestType] = None
    memory_enabled: Optional[bool] = None
    retrieved_memory_ids: list[str] = field(default_factory=list)
    new_memory_ids: list[str] = field(default_factory=list)


@dataclass
class Conversation:
    id: str
    customer_id: str
    title: str
    status: Literal["Active", "Closed", "Escalated"]
    started_at: str
    updated_at: str
    issue_id: Optional[str] = None
    messages: list[Message] = field(default_factory=list)


@dataclass
class AgentTurnResult:
    """Structured result returned by the agent function on every customer message."""

    assistant_message: Message
    classification: RequestType
    memory_enabled: bool
    retrieved_memories: list[MemoryItem]
    newly_stored_memories: list[MemoryItem]
    attempted_steps: list[ResolutionStep]
    active_issue: Optional[Issue]
    handoff: Optional[Handoff] = None
    latency_ms: int = 0

# I Built an AI Support Agent That Remembers with Hindsight

## 1. The Problem — AI That Forgets

Imagine video editor Maya Patel contacting support because 1.2GB 4K ProRes uploads stall at ~60% in CloudVault Desktop. During her first session, she shares her app version (`v4.2.1`), her OS (`macOS 14.5` on Apple Silicon M3), and confirms that clearing the upload cache and disabling her VPN did not fix the stall.

Two days later, she opens a new session. A stateless chatbot greets her like a stranger, asks for her OS and app version again, and suggests clearing the cache and disabling the VPN—the exact steps that already failed.

Conventional chatbots lose continuity because each session starts with an empty prompt buffer. Even passing raw conversation history into a context window fails across weeks, multiple tickets, or separate devices, burying critical facts—like which fix failed—inside noisy transcripts. Real support continuity requires customer-specific persistent memory.

![Three Interactions Timeline](assets/three-interactions-timeline.svg)

---

## 2. Introducing Our Solution

To solve this, I built **Geny Support Desk**, a persistent-memory customer support agent modeled around [Hindsight](https://hindsight.vectorize.io/). Across separate sessions, the agent:

- **Remembers customer environments and issue history** via typed `Customer`, `Issue`, and `MemoryItem` records.
- **Tracks troubleshooting outcomes** (`Failed`, `Worked`, or `Pending`) on every `ResolutionStep`.
- **Avoids repeating failed fixes** by checking prior `Failed Fix` memories before drafting a reply.
- **Tailors responses to request intent** (`New Issue`, `Returning Issue`, `Follow-up`, `Status Request`, or `Escalation`).
- **Extracts durable facts** after each turn while blocking credentials.
- **Escalates sensitive or unresolved cases** with a structured `Handoff` brief.

**The agent doesn't simply remember conversations. It remembers what matters for solving the next problem.**

---

## 3. System Architecture

The repository separates the user interface from the orchestration and memory layer through a typed Python service boundary (`src/agent_service.py` and `src/models.py`).

![System Architecture](architecture-diagram/architecture.svg)

### Implemented Components

- **Frontend (`app.py`, `src/ui/*`)**: Built with **Streamlit** (`streamlit>=1.38.0`), providing a chat timeline (`chat_view.py`), live memory inspector (`memory_panel.py`), escalation panel (`escalation_panel.py`), ticket dashboard (`ticket_dashboard.py`), and a **Hindsight Memory ON/OFF** toggle (`sidebar.py`).
- **Agent Workflow (`src/agent_service.py`)**: `SupportAgentService.send_customer_message()` runs validation, secret detection, request classification, memory retrieval, response synthesis, ticket updates, and memory retention.
- **Domain Contracts (`src/models.py`)**: Dataclasses (`Customer`, `MemoryItem`, `ResolutionStep`, `Issue`, `Handoff`, `Message`, `Conversation`, `AgentTurnResult`) decouple UI components from backend internals.
- **Memory & Data Store (`src/mock_data.py`)**: Currently uses a deterministic in-memory store (`build_initial_store()`) modeling Hindsight's `recall` and `retain` flow so the full system runs and tests offline (`tests/test_agent_service.py`).

Every message follows six stages:

`Customer Message` → `Request Classification` → `Hindsight Memory Retrieval` → `Context-Aware Reasoning` → `Response Generation` → `Memory Update`

When `_classify_request()` detects a refund, account lock, or explicit human request, `escalate_conversation()` marks the ticket `Escalated` and builds a `Handoff` brief with customer context and attempted steps. *(Live FastAPI endpoints, PostgreSQL persistence, a Next.js frontend, and an external LLM call are planned drop-in replacements behind `SupportAgentService`, not yet wired in this prototype.)*

---

## 4. The Core Innovation — Hindsight Persistent Memory

Instead of stuffing raw transcripts into prompts, [Hindsight](https://github.com/vectorize-io/hindsight) organizes [agent memory](https://vectorize.io/what-is-agent-memory) around selective retention and relevance-scored recall. Each `MemoryItem` stores a category (`Environment`, `Preference`, `Issue History`, `Failed Fix`, `Verified Resolution`, `Constraint`), a source (`Customer Statement`, `Confirmed Outcome`, `System Data`, `Agent Inference`), an optional `issue_id`, and a `superseded` flag.

![Hindsight Memory Lifecycle](assets/hindsight-memory-lifecycle.svg)

The per-turn lifecycle runs as: `INTERACTION` → `RETAIN` → `STORE` → `RECALL` → `REASON` → `RESPOND`.

### Retrieval Before Reasoning

Before drafting a reply, `_retrieve_relevant_memories()` excludes superseded records, scores active memories via token overlap plus boosts for `Environment`, `Failed Fix`, `Constraint`, and matching `issue_id`, and keeps up to 5 items scoring `>= 0.72`:

```python
def _retrieve_relevant_memories(
    self, customer_id: str, query: str, issue_id: Optional[str]
) -> list[MemoryItem]:
    all_active = self.get_customer_memories(customer_id, include_superseded=False)
    query_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))

    scored: list[tuple[float, MemoryItem]] = []
    for mem in all_active:
        mem_tokens = set(re.findall(r"[a-z0-9]+", mem.content.lower()))
        overlap = len(query_tokens & mem_tokens)
        score = 0.55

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

        score = round(min(score + min(overlap * 0.06, 0.24), 0.99), 2)
        if score >= 0.72:
            mem.relevance_score = score
            scored.append((score, mem))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:5]]
```

### Retaining Facts & Avoiding Failed Steps

After reasoning, `_add_memory()` writes compact facts marked `is_new=True`. At the start of the next turn, `send_customer_message()` clears prior `is_new` flags so `src/ui/memory_panel.py` visually separates **Retrieved** memories (blue border, recalled before replying) from **Newly Stored** memories (green `NEW` badge, extracted after the turn). Meanwhile, `_generate_memory_aware_response()` reads `active_issue.resolutions` for `outcome == "Failed"`, explicitly skips those steps, and moves directly to the next diagnostic action.

Hindsight resources:
- GitHub: [https://github.com/vectorize-io/hindsight](https://github.com/vectorize-io/hindsight)
- Docs: [https://hindsight.vectorize.io/](https://hindsight.vectorize.io/)
- Overview: [https://vectorize.io/what-is-agent-memory](https://vectorize.io/what-is-agent-memory)

---

## 5. Three Interactions, One Customer

The repository ships a complete three-interaction scenario for **Maya Patel** (`cust_maya`, Northstar Film Co.):

### Interaction 1 — First Contact (`CONV-001`, `ISS-1042`)

Maya reports that 1.2GB 4K ProRes uploads stall at ~60% on `CloudVault Desktop v4.2.1` (`macOS 14.5`, Apple Silicon M3). Clearing the upload cache (`RES-201`) and disabling her studio VPN (`RES-202`) both fail. The agent retains `MEM-101` (`Environment`), `MEM-102` (`Issue History`), `MEM-103` and `MEM-104` (`Failed Fix`), and `MEM-105` (`Preference`).

### Interaction 2 — Customer Returns (`CONV-002`)

Maya opens a new session: *"Hi again, my large video uploads are still stalling around 60% and failing. What should I try next?"*

| Behavior | Without Memory (`memory_enabled=False`) | With Hindsight (`memory_enabled=True`) |
| --- | --- | --- |
| **Context** | Starts from zero; `0` memories recalled. | Recalls `MEM-101`–`MEM-105` before replying. |
| **Questions** | Asks for app version and OS again. | Confirms `Desktop v4.2.1` on `macOS 14.5` automatically. |
| **Next Step** | Recommends clearing cache and disabling VPN again. | Skips both `Failed` steps; recommends **Chunked Transfer Mode (64MB)** + disabling **HTTP/3 (QUIC)**. |

Once Maya confirms an 800MB upload completed cleanly, `ISS-1042` transitions to `Resolved` and stores a `Verified Resolution` memory.

### Interaction 3 — Context-Aware Resolution

Later, Maya asks whether a shared-folder batch export hang on the same Mac is related. The agent recalls her `Verified Resolution` on `ISS-1042` (`+0.20` relevance boost for related-issue queries), opens a new linked ticket, and advises capping **Max Parallel Exports** to `2` to prevent transport queue saturation—or escalating with her full macOS diagnostic trail. If she requests a 50% subscription refund, `_classify_request()` flags `Escalation` and attaches her environment and attempted steps to a `Handoff` brief.

---

## 6. Safety, Reliability, and Human Handoff

![Human Escalation Workflow](assets/human-escalation-workflow.svg)

1. **Scoped Retrieval**: Memories are partitioned by `customer_id` and filtered by the `0.72` score threshold so unrelated records stay out of context.
2. **Correcting Stale Memories**: Version upgrades and UI edits (`correct_memory_fact()`) mark outdated facts `superseded=True` instead of deleting history silently:

```python
def correct_memory_fact(
    self, customer_id: str, memory_id: str, corrected_content: str
) -> MemoryItem:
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
```

3. **Fact Provenance**: `MemorySource` separates `Confirmed Outcome` and `Customer Statement` from `Agent Inference`.
4. **Secret Filtering**: `SENSITIVE_PATTERNS` detects payment card numbers and `password` / `api_key` / `secret_token` values, aborting memory writes (`newly_stored_memories == []`) and warning the user.
5. **Human Approval & Escalation**: Refunds, billing overrides, and workspace locks (e.g., Elena Rostova's `ISS-1051`) trigger `escalate_conversation()`, generating a `Handoff` brief with `customer_context`, `attempted_steps`, and `recommended_next_action`.

---

## 7. Engineering Challenges and Lessons

- **Memory vs. Chat History**: Compressing turns into typed `MemoryItem` records and `ResolutionStep` outcomes prevents prompt bloat while keeping cross-session context actionable.
- **Retrieval Relevance**: Boosting `Environment` (`+0.25`) and `Failed Fix` / `Constraint` (`+0.22`) ensures critical constraints surface even on vague follow-ups like *"uploads still failing."*
- **Failed-Step Avoidance**: Explicit `StepOutcome` states (`Failed`, `Worked`, `Pending`) make avoiding failed advice deterministic rather than relying on LLM prose summarization.
- **Contradictions & Upgrades**: Superseding old facts (`superseded=True`) preserves auditability without polluting active recall.
- **Privacy vs. Utility**: Pre-storage regex screening keeps credentials out of persistent memory while still assisting the user.

---

## 8. What's Next?

The current prototype runs deterministically with synthetic data (`src/mock_data.py`) and a Streamlit UI so every memory transition can be verified in automated tests (`tests/test_agent_service.py`). Behind the `SupportAgentService` contract, the planned production upgrades are:

- **Live Hindsight Engine**: Swap `_retrieve_relevant_memories()` and `_add_memory()` for Hindsight's `recall`, `retain`, and `reflect` APIs.
- **LLM Reasoning**: Replace deterministic response templates with an LLM grounded on retrieved memories and ticket state.
- **FastAPI + PostgreSQL**: Expose `SupportAgentService` over FastAPI backed by PostgreSQL for durable multi-tenant ticket and handoff persistence.
- **Web Frontend**: Pair the API with a Next.js + TypeScript support console.

**An AI support agent becomes more useful when every interaction makes its next interaction better.**

---

### Resources

- **Project Codebase**: `app.py`, `src/agent_service.py`, `src/models.py`, `src/mock_data.py`
- **Hindsight on GitHub**: [https://github.com/vectorize-io/hindsight](https://github.com/vectorize-io/hindsight)
- **Hindsight Documentation**: [https://hindsight.vectorize.io/](https://hindsight.vectorize.io/)
- **What Is Agent Memory?**: [https://vectorize.io/what-is-agent-memory](https://vectorize.io/what-is-agent-memory)

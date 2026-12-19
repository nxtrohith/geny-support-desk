# AGENTS.md — Geny Support Desk (ShopEase Help Center)

Context and architecture guide for AI agents working on this repository.

## Project Goal (Hackathon Round 1)

We are building a **lean, working prototype for a Hackathon Round 1 demo video** — a persistent-memory AI customer support agent powered by **Hindsight**.

- **Why Hindsight matters:** Hindsight accounts for **25% of the judging criteria**. The demo must visibly prove that memory *changes the quality of the answer* (recalling prior context, skipping failed troubleshooting steps, saving durable facts/outcomes, handling corrections, and contrasting Memory ON vs. OFF).
- **What this is NOT:** Ignore the 5-day schedule and heavy architecture suggestions in the reference PDF (no Next.js, no FastAPI backend, no PostgreSQL, no LangGraph, no multi-CRM integrations). We only need a clean, believable, working **Python + Streamlit + Hindsight** prototype.
- **Core rule:** Keep changes minimal and demo-focused. The Streamlit UI is already built and working.

## Tech Stack

- **Language:** Python 3.12 (`.venv/`)
- **UI:** Streamlit (`>=1.38.0`)
- **Tests:** pytest (`>=8.0.0`) + Streamlit `AppTest`
- **Memory Layer:** [Hindsight Cloud](https://hindsight.vectorize.io/) via `hindsight-client` (`src/hindsight_adapter.py`)
- **LLM Layer:** Google Gemini via `google-genai` (`src/llm_client.py`)
- **Current State:** `SupportAgentService` now calls **Hindsight Cloud** (recall/retain per customer bank) and **Gemini** (grounded reply drafting), with automatic fallback to the deterministic in-memory mock store when API keys are unset or unreachable.

## Repository Map

```text
r:\geny-support-desk\
├── app.py                      # Entry point: ShopEase Help Center split-screen UI
├── requirements.txt            # streamlit, pytest, hindsight-client, google-genai, python-dotenv
├── .env.example                # HINDSIGHT_API_KEY, HINDSIGHT_BASE_URL, GEMINI_API_KEY, GEMINI_MODEL
├── pyproject.toml              # pytest config (pythonpath = ["."])
├── src/
│   ├── models.py               # Typed dataclasses shared by UI and service layer
│   ├── mock_data.py            # Synthetic shoppers, orders, chats, memories, DEMO_PROMPTS
│   ├── hindsight_adapter.py    # Hindsight Cloud adapter (per-customer bank_id, graceful fallback)
│   ├── llm_client.py           # Google Gemini client (grounded Memory ON vs stateless OFF replies)
│   ├── agent_service.py        # SupportAgentService (orchestrates Hindsight + Gemini + fallback)
│   ├── failed_steps.py         # Failed-step detection (regex fallback) + fuzzy step dedupe
│   ├── privacy.py              # contains_sensitive(): Luhn card check + credential patterns
│   └── ui/
│       ├── sidebar.py          # Shopper switcher, Memory ON/OFF toggle, chats, demo reset
│       ├── chat_view.py        # Chat timeline + Quick Demo Prompts + input
│       ├── memory_panel.py     # 4-step live memory workflow, Already Tried, Recalled/Saved/All, inline fact correction
│       ├── escalation_panel.py # Human handoff summary card + .md export
│       ├── ticket_dashboard.py # "My Orders & Requests" tab
│       └── styles.py           # Custom CSS & HTML helpers
└── tests/
    ├── test_agent_service.py   # unit + AppTest smoke tests
    └── test_live_integration.py # live Hindsight+Gemini round-trip (RUN_LIVE=1)
```

*(Note: `README.md` still references an older "CloudVault Studio" SaaS upload draft. The actual app, mock data, and tests are **ShopEase Help Center** — e-commerce product support, returns, replacements, and refunds. `architecture-diagram/`, `article-page/`, `article.md`, and `assets/` are supporting visual/article materials, not runtime app code.)*

## Architecture & Hindsight Swap Seam

```text
Streamlit UI (src/ui/*)
        │  calls typed methods using src/models.py dataclasses
        ▼
SupportAgentService (src/agent_service.py)
        ├── Mock now: in-memory dict from src/mock_data.py
        └── Target:   Hindsight recall/retain + LLM response (leave UI untouched)
```

### Key `SupportAgentService` Methods (Keep Signatures Stable)

- **Shoppers & Chats:** `list_customers()`, `get_customer()`, `get_customer_conversations()`, `get_conversation()`, `start_new_conversation()`
- **Memory:** `get_customer_memories()`, `get_memories_by_ids()`, `correct_memory_fact()`
- **Orders / Tickets:** `list_tickets()`, `get_ticket()`, `update_ticket_status()`
- **Escalations:** `list_handoffs()`, `get_handoff_for_issue()`, `escalate_conversation()`
- **Turn Execution:** `send_customer_message(customer_id, conversation_id, user_message, memory_enabled, ...)` → returns `AgentTurnResult`
- **Demo Utility:** `reset_demo_data()`

### Seeded Demo Personas (`src/mock_data.py`)

| ID | Shopper | Product / Issue | Demo Role |
|---|---|---|---|
| `cust_maya` | Maya Patel | PulsePods Pro Wireless Headphones (`ORD-4821`) | Primary hero demo: returning customer, failed fixes already logged, Memory ON vs. OFF contrast, resolution or escalation |
| `cust_daniel` | Daniel Kim | AeroBrew Smart Coffee Maker | Shipping address update / superseding stale memory, leak resolution |
| `cust_elena` | Elena Rostova | Damaged standing desk claim | Already escalated; status check + delivery photo note |

## Non-Negotiable Behavioral Rules (Demo & Hindsight)

When wiring in real Hindsight + LLM, preserve these behaviors (already covered by tests):

1. **Recall before answering:** On every turn with `memory_enabled=True`, retrieve relevant customer + issue memories before generating the reply.
2. **Failed-step avoidance:** Troubleshooting steps marked `Failed` must not be recommended again as new suggestions.
3. **Write durable facts, not transcripts:** Extract compact facts, preferences, failed fixes, and verified resolutions after each turn — do not dump raw chat transcripts into Hindsight.
4. **Supersede stale facts:** Corrections (`correct_memory_fact()`) mark the old memory as `superseded=True` and store the new verified fact.
5. **Privacy guardrail:** Never store passwords, API keys, CVVs, or payment card numbers (`SENSITIVE_PATTERNS` in `src/agent_service.py`).
6. **Memory ON vs. OFF contrast:** When `memory_enabled=False`, retrieve nothing, store nothing, and return a generic stateless reply.
7. **Human escalation:** Requests like instant refunds or high-risk actions escalate with a structured `Handoff` summary rather than pretending to execute autonomous changes.
8. **Synthetic data only:** All customer data is fictional for the demo.

## Verification & Run Commands

```powershell
# Run automated tests (unit + Streamlit AppTest smoke test)
.\.venv\Scripts\pytest.exe -v

# Launch the Streamlit demo app
.\.venv\Scripts\streamlit.exe run app.py
```

Baseline status: **9/9 tests passing** (unit tests + Hindsight/Gemini hook test + Streamlit AppTest smoke test).

## What Still Needs to Be Done (For Recording)

1. Copy `.env.example` to `.env` and fill in `HINDSIGHT_API_KEY` and `GEMINI_API_KEY`.
2. Smoke-test live Hindsight Cloud recall/retain and Gemini replies in the Streamlit app (`Testing Options` shows live green dots).
3. Update `README.md` to match ShopEase Help Center if submitting the repo alongside the video.

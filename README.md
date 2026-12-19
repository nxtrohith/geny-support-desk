# Geny Support Desk — ShopEase Help Center

A lean **Streamlit + Hindsight Cloud + Google Gemini** prototype demonstrating a **persistent-memory AI customer support agent** that remembers customer history, skips failed troubleshooting steps, saves durable facts across sessions, and escalates sensitive requests with a structured handoff summary.

## Key Features

- **Hindsight Cloud Persistent Memory** ([src/hindsight_adapter.py](src/hindsight_adapter.py)): Isolates each shopper in their own memory bank (`{prefix}-{customer_id}` with a unique random suffix per created profile so resets never collide), recalls relevant context *before* answering, and retains durable facts/corrections (never raw chat transcripts). Falls back gracefully to the in-memory store if keys are missing or unreachable.
- **Google Gemini Grounded Replies & Extraction** ([src/llm_client.py](src/llm_client.py)): Uses `gemini-3.5-flash-lite` to draft warm, grounded replies with Memory **ON** (including multi-turn `previous_messages` history and avoiding previously failed steps), extracts compact durable facts for free-text messages via `extract_durable_fact()`, and returns genuinely stateless replies with Memory **OFF**.
- **Starts Completely Blank**: No pre-seeded mock customers or stale data — create any shopper profile directly in the UI to test live persistence and isolation.
- **Live Memory Workflow Panel**: Visual 4-step strip, **Already Tried** badges (`Failed`, `Worked`, `Pending`), **Recalled / Saved Now / All** memory tabs, and inline fact correction that supersedes stale memories.
- **Memory ON / OFF Comparison Toggle**: Switch between persistent memory and a stateless baseline in the sidebar to clearly contrast response quality.
- **Privacy Guardrail**: Blocks storing passwords, API keys, CVVs, or payment card numbers in memory.
- **Human Escalation Handoff**: Generates a structured specialist summary card with `.md` export for requests like instant refunds.
- **My Orders & Requests Tab**: Filterable order/ticket view synced with the chat workflow.
- **Demo Controls**: One-click **Clear Session Data**, **Simulate Error**, and live **Hindsight / Gemini** connection dots inside **Testing Options**.

## Quick Start

```powershell
# 1. Install dependencies (if not already installed in .venv)
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 2. Configure environment variables
Copy-Item .env.example .env
# Add your HINDSIGHT_API_KEY and GEMINI_API_KEY in .env

# 3. Run the Streamlit app
.\.venv\Scripts\streamlit.exe run app.py
```

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `HINDSIGHT_API_KEY` | *(required for live)* | Hindsight Cloud API key (`hsk_...`) |
| `HINDSIGHT_BASE_URL` | `https://api.hindsight.ai` | Hindsight Cloud API endpoint |
| `HINDSIGHT_BANK_PREFIX` | `shopease-demo` | Prefix for per-customer memory banks |
| `GEMINI_API_KEY` | *(required for live)* | Google AI Studio API key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model used for reply drafting |

## Recommended 2–3 Minute Demo Walkthrough

1. **Create a Customer:** Open the app (it starts completely empty) and create a customer profile with a product name and optional order ID. Each customer gets a unique, isolated Hindsight Cloud bank.
2. **Capture Initial Memory (Memory ON):** Describe an issue and what troubleshooting steps already failed. Hindsight Cloud saves compact durable facts (shown on the right panel).
3. **Stateless Baseline (Memory OFF):** Start a **+ New Chat**, toggle **Remember my history** **OFF**, and ask the same follow-up. Gemini responds from scratch with no prior history or memories.
4. **Persistent Memory (Memory ON):** Start another **+ New Chat**, toggle **Remember my history** **ON**, and ask again. Hindsight Cloud recalls the prior issue and failed steps, Gemini uses prior turns in the current chat (`previous_messages`), and skips failed suggestions.
5. **Resolution, Correction, or Escalation:** Confirm a fix works (`Verified Resolution`), edit a saved fact inline (superseding the old fact), or ask for an instant refund to generate the **Human Escalation Handoff** card with `.md` export.
6. Check **Testing Options** in the sidebar to verify green dots for **Hindsight Cloud Live** and **Gemini Live**.

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```

*(Note: Automated tests run without live API calls using fake/unconfigured adapters and include a Streamlit `AppTest` smoke test.)*

## Architecture

```text
Streamlit UI (app.py, src/ui/*)
        │  typed dataclasses (src/models.py)
        ▼
SupportAgentService (src/agent_service.py)
        ├── HindsightCloudAdapter (src/hindsight_adapter.py) → per-customer bank recall/retain
        ├── GeminiSupportLLM      (src/llm_client.py)        → multi-turn ON vs stateless OFF replies + fact extraction
        └── In-Memory Store       (build_empty_store())      → blank-start local state & deterministic fallback
```

# Geny Support Desk — ShopEase Help Center

A lean **Streamlit + Hindsight Cloud + Google Gemini** prototype demonstrating a **persistent-memory AI customer support agent** that remembers customer history, skips failed troubleshooting steps, saves durable facts across sessions, and escalates sensitive requests with a structured handoff summary.

## Key Features

- **Hindsight Cloud Persistent Memory** ([src/hindsight_adapter.py](src/hindsight_adapter.py)): Isolates each shopper in their own memory bank (`{prefix}-{customer_id}`), recalls relevant context *before* answering, and retains durable facts/corrections (never raw chat transcripts). Falls back gracefully to the in-memory mock store if keys are missing or unreachable.
- **Google Gemini Grounded Replies** ([src/llm_client.py](src/llm_client.py)): Uses `gemini-3.5-flash-lite` to draft warm, grounded replies with Memory **ON** (avoiding previously failed steps) and genuinely stateless replies with Memory **OFF**.
- **Live Memory Workflow Panel**: Visual 4-step strip, **Already Tried** badges (`Failed`, `Worked`, `Pending`), **Recalled / Saved Now / All** memory tabs, and inline fact correction that supersedes stale memories.
- **Memory ON / OFF Comparison Toggle**: Switch between persistent memory and a stateless baseline in the sidebar to clearly contrast response quality.
- **Privacy Guardrail**: Blocks storing passwords, API keys, CVVs, or payment card numbers in memory.
- **Human Escalation Handoff**: Generates a structured specialist summary card with `.md` export for requests like instant refunds.
- **My Orders & Requests Tab**: Filterable order/ticket view synced with the chat workflow.
- **Demo Controls**: One-click **Reset Demo Data**, **Simulate Error**, and live **Hindsight / Gemini** connection dots inside **Testing Options**.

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

1. Start on **Maya Patel** (*PulsePods Pro Wireless Headphones*, `ORD-4821`). Notice the right panel already shows her previously **Failed** troubleshooting steps.
2. **Stateless Baseline (Memory OFF):** Toggle **Remember my history** **OFF** in the sidebar and click **"Left earbud still won't pair"**. Gemini responds from scratch and asks for her order details / basic checks.
3. **Persistent Memory (Memory ON):** Click **+ New Chat**, toggle **Remember my history** **ON**, and send the same prompt. Hindsight Cloud recalls her order and failed fixes, skips them, and saves a new durable fact on the right.
4. **Resolution or Escalation:** Click **"Firmware reset worked!"** to resolve `ORD-4821` and store a `Verified Resolution`, or **"Ask for instant refund"** to generate the **Human Escalation Handoff** card.
5. **Fact Correction (Bonus):** Switch to **Daniel Kim** and correct a saved shipping address fact to show stale memory being superseded.
6. Check **Testing Options** in the sidebar to verify green dots for **Hindsight Cloud Live** and **Gemini Live**.

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```

*(Note: Automated tests run without live API calls using mock/fake adapters and include a Streamlit `AppTest` smoke test.)*

## Architecture

```text
Streamlit UI (app.py, src/ui/*)
        │  typed dataclasses (src/models.py)
        ▼
SupportAgentService (src/agent_service.py)
        ├── HindsightCloudAdapter (src/hindsight_adapter.py) → per-customer bank recall/retain
        ├── GeminiSupportLLM      (src/llm_client.py)        → grounded ON vs stateless OFF replies
        └── Mock Fallback         (src/mock_data.py)         → deterministic synthetic demo store
```

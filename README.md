# Geny Support Desk

A clean Streamlit frontend prototype for a **persistent-memory AI customer support agent** (modeled after the *RecallDesk / Hindsight* build plan), built with deterministic synthetic mock data and a clean Python service boundary so the real Hindsight + LLM backend can be swapped in seamlessly.

## Key Features

- **Customer Support Chat Interface**: Clean chat timeline showing customer and AI agent messages, request classification badges, timestamps, loading indicators, error alerts, and one-click Quick Demo Prompts.
- **Customer Profile Selector & Conversation History**: Switch between 3 seeded **CloudVault Studio** customer profiles (*Maya Patel*, *Daniel Kim*, *Elena Rostova*), browse previous conversation sessions, or start a **+ New Conversation** to test cross-session recall.
- **Hindsight Memory ON/OFF Comparison Toggle**: Flip between persistent memory mode and a stateless baseline to directly compare response quality and failed-step avoidance.
- **Live Memory Visualization Panel**:
  - **Previously Attempted Troubleshooting Steps** highlighted with `Failed — Do Not Repeat`, `Worked`, and `Pending` badges.
  - **Retrieved Customer Memories** recalled before drafting the latest reply (with relevance scores, sources, and timestamps).
  - **Newly Stored Memories** extracted after each turn, plus an inline **Correct a remembered fact** editor that supersedes stale facts.
- **Human Escalation Summary Panel**: Automatically generated (or manually triggered) handoff brief with escalation reason, customer environment, attempted steps, queue status, and `.md` export.
- **Support Ticket Dashboard**: KPI cards and filterable ticket console (`Open`, `Resolved`, `Escalated`) with inline status updates and one-click jump to chat.
- **Demo Reset & Error Simulation**: Restore seeded data anytime with **Reset Demo Data**, or toggle **Simulate Backend Error** to test recoverable error banners.

## Quick Start

```powershell
# 1. Activate the virtual environment (or create one if needed)
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the Streamlit app
streamlit run app.py
```

## Recommended 2-Minute Demo Walkthrough

1. Start on **Maya Patel** (`Session 2: Return contact`). Notice in the right panel that Session 1 already logged her environment (`CloudVault Desktop v4.2.1` on `macOS 14.5`) and two **Failed** troubleshooting steps (clearing cache & disabling VPN).
2. **Test Stateless Baseline**: Toggle **Enable Hindsight Memory** **OFF** in the sidebar and click **"Return: Upload still failing (500MB+)"**. Notice the stateless bot asks for her OS/version again and recommends clearing cache and disabling VPN.
3. **Test Persistent Memory**: Click **+ New Conversation**, toggle **Enable Hindsight Memory** **ON**, and send the same prompt. Notice the agent recalls her exact setup, skips both failed fixes, recommends **Chunked Transfer Mode + disabling HTTP/3**, and displays retrieved & newly stored memories on the right.
4. **Confirm Resolution or Trigger Escalation**: Click **"Try fix: Chunked uploads worked!"** to resolve `ISS-1042` and save a `Verified Resolution` memory, or click **"Escalate: Request billing refund"** to watch the **Human Escalation Summary Panel** populate automatically.
5. Check the **Ticket Dashboard** and **Human Escalations** tabs, then click **Reset Demo Data** in the sidebar to reset cleanly.

## Swapping Mock Data for the Real Backend

All UI components call typed methods on `SupportAgentService` in `src/agent_service.py` using dataclasses from `src/models.py`:

- `list_customers()`, `get_customer_conversations()`, `start_new_conversation()`
- `send_customer_message(customer_id, conversation_id, user_message, memory_enabled)`
- `get_customer_memories()`, `correct_memory_fact()`
- `list_tickets()`, `update_ticket_status()`, `escalate_conversation()`, `reset_demo_data()`

Replace the mock internals in `src/agent_service.py` with your Hindsight recall/retain calls + LLM workflow (or FastAPI client) without modifying the Streamlit UI files in `src/ui/`.

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```


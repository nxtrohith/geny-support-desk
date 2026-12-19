"""Thin Google Gemini client for ShopEase Help Center response drafting.

Uses the official `google-genai` SDK. If `GEMINI_API_KEY` is missing or a call
fails, callers gracefully fall back to the deterministic response layer so the
demo never crashes during recording.
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from src.models import Customer, Issue, MemoryItem, Message, RequestType, ResolutionStep

_PLACEHOLDER_PREFIXES = ("your_", "replace_", "changeme")


def _clean_env(name: str, default: str = "") -> str:
    value = os.getenv(name, default).strip()
    if value.lower().startswith(_PLACEHOLDER_PREFIXES):
        return ""
    return value


class GeminiSupportLLM:
    """Wrapper around Google Gemini for grounded support replies."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else _clean_env("GEMINI_API_KEY")).strip()
        self.model = (
            model
            or _clean_env("GEMINI_MODEL", "gemini-3.5-flash-lite")
            or "gemini-3.5-flash-lite"
        )
        self.last_error: Optional[str] = None
        self._client = None

        if self.api_key:
            try:
                from google import genai

                from google.genai import types

                timeout_s = float(_clean_env("GEMINI_TIMEOUT_S", "20") or 20)
                self._client = genai.Client(
                    api_key=self.api_key,
                    http_options=types.HttpOptions(
                        timeout=int(timeout_s * 1000),
                        retry_options=types.HttpRetryOptions(attempts=2),
                    ),
                )
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                self.last_error = f"Gemini init failed: {exc}"
                self._client = None

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    @property
    def status_label(self) -> str:
        if self.is_configured and not self.last_error:
            return f"Gemini Live ({self.model})"
        if self.is_configured and self.last_error:
            return f"Gemini Fallback ({self.model})"
        return "Deterministic Reply (no GEMINI_API_KEY)"

    def draft_reply(
        self,
        user_message: str,
        customer: Customer,
        classification: RequestType,
        memory_enabled: bool,
        retrieved_memories: list[MemoryItem],
        active_issue: Optional[Issue],
        failed_steps: list[ResolutionStep],
        has_sensitive: bool = False,
        handoff_created: bool = False,
        previous_messages: Optional[list[Message]] = None,
        max_history_messages: int = 12,
    ) -> Optional[str]:
        """Generate a shopper-friendly reply, or return None to trigger fallback."""
        if not self._client:
            return None

        if has_sensitive:
            return None  # Keep deterministic privacy refusal exact and auditable

        try:
            if not memory_enabled:
                prompt = (
                    "You are a generic, STATELESS ShopEase customer support chatbot with NO access "
                    "to order history, customer profile, or prior conversations.\n"
                    "The customer says:\n"
                    f'"{user_message}"\n\n'
                    "Reply briefly (3-5 short sentences or bullets) like a typical forgetful support bot: "
                    "politely ask for their order number/model, and suggest basic first-step troubleshooting "
                    "(such as a factory reset, restarting, or checking connections) as if starting from scratch. "
                    "Do NOT invent any order numbers or past history."
                )
                contents = prompt
            else:
                mem_lines = "\n".join(
                    f"- [{m.category} | {m.source}] {m.content}" for m in retrieved_memories
                ) or "- (none)"
                failed_lines = "\n".join(
                    f"- {s.action} (FAILED — DO NOT recommend again)" for s in failed_steps
                ) or "- (none)"
                order_info = "None"
                if active_issue:
                    order_info = (
                        f"Order #{active_issue.order_id} — {active_issue.item_name} "
                        f"({active_issue.status}, Return window: {active_issue.return_window_status})"
                    )
                pending_lines = "\n".join(
                    f"- {s.action}"
                    for s in (active_issue.resolutions if active_issue else [])
                    if s.outcome == "Pending"
                )
                pending_note = (
                    f"Next step already queued for this order (recommend this one):\n{pending_lines}\n"
                    if pending_lines
                    else ""
                )
                escalation_note = (
                    "\nNote: A human specialist handoff card was just created for this request. "
                    "Tell the shopper you cannot execute instant refunds autonomously, reassure them "
                    "that a specialist now has their full context and already-tried steps."
                    if handoff_created
                    else ""
                )
                prompt = (
                    "You are ShopEase Help Center's persistent-memory AI support assistant.\n"
                    "Rules:\n"
                    "1. Use the recalled Hindsight memories and prior messages in this chat naturally so the shopper does NOT repeat themselves.\n"
                    "2. NEVER recommend any troubleshooting step listed under FAILED STEPS as a new suggestion; "
                    "briefly acknowledge you're skipping them.\n"
                    "3. Do not invent facts, order IDs, or claim to process refunds autonomously.\n"
                    "4. Keep the reply crisp, warm, and scannable (4-6 short lines / bullets max).\n\n"
                    f"Shopper: {customer.display_name} ({customer.company})\n"
                    f"Active Order: {order_info}\n"
                    f"Request Type: {classification}\n"
                    f"Recalled Memories:\n{mem_lines}\n\n"
                    f"FAILED STEPS (DO NOT REPEAT):\n{failed_lines}\n"
                    f"{pending_note}"
                    f"{escalation_note}\n\n"
                    f'Shopper message: "{user_message}"'
                )
                contents = self._build_contents(prompt, previous_messages, max_history_messages)

            response = self._client.models.generate_content(
                model=self.model,
                contents=contents,
            )
            text = getattr(response, "text", None)
            if text and text.strip():
                self.last_error = None
                return text.strip()
            return None
        except Exception as exc:
            self.last_error = f"Gemini error: {exc}"
            return None

    @staticmethod
    def _build_contents(
        prompt: str,
        previous_messages: Optional[list[Message]],
        max_history_messages: int,
    ):
        """Build multi-turn Gemini `contents` from prior chat messages plus current prompt."""
        if not previous_messages or max_history_messages <= 0:
            return prompt

        recent = [m for m in previous_messages[-max_history_messages:] if m.content.strip()]
        if not recent:
            return prompt

        from google.genai import types

        contents = [
            types.Content(
                role="user" if msg.role == "customer" else "model",
                parts=[types.Part.from_text(text=msg.content)],
            )
            for msg in recent
        ]
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt)],
            )
        )
        return contents

    def extract_durable_fact(self, user_message: str, customer: Customer) -> Optional[str]:
        """Extract one compact, durable customer/issue fact from a message (optional)."""
        if not self._client:
            return None
        try:
            prompt = (
                "Extract ONE short, durable customer-support fact (max 18 words) from this message "
                "worth remembering in future sessions (product issue, preference, constraint, outcome, "
                "or address/order update). Do NOT include greetings, small talk, or sensitive data "
                "(passwords, card numbers, CVVs). If there is no durable fact, reply exactly: NONE.\n\n"
                f"Shopper: {customer.display_name} ({customer.product_version})\n"
                f'Message: "{user_message}"'
            )
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            text = (getattr(response, "text", None) or "").strip()
            if not text or text.upper() == "NONE":
                return None
            return text.strip('"').strip()
        except Exception as exc:
            self.last_error = f"Gemini extract error: {exc}"
            return None

    def suggest_next_step(
        self,
        user_message: str,
        customer: Customer,
        active_issue: Optional[Issue],
        failed_steps: list[ResolutionStep],
        retrieved_memories: list[MemoryItem],
    ) -> Optional[str]:
        """Propose ONE new troubleshooting step that avoids every failed step, or None."""
        if not self._client:
            return None
        try:
            failed = "\n".join(f"- {s.action}" for s in failed_steps) or "- (none)"
            mems = "\n".join(f"- {m.content}" for m in retrieved_memories) or "- (none)"
            item = (active_issue.item_name if active_issue else "") or customer.product_version
            prompt = (
                "You are a support troubleshooting planner. Suggest ONE concrete, different "
                "troubleshooting step (max 15 words, imperative) for the product issue below. "
                "It must NOT repeat or rephrase any step already tried. If nothing sensible "
                "is left to try, reply exactly: NONE.\n\n"
                f"Product: {item}\n"
                f"Already tried (all failed):\n{failed}\n"
                f"Known facts:\n{mems}\n"
                f'Shopper message: "{user_message}"'
            )
            response = self._client.models.generate_content(model=self.model, contents=prompt)
            text = (getattr(response, "text", None) or "").strip().strip('"').strip()
            if not text or text.upper().startswith("NONE"):
                return None
            self.last_error = None
            return text
        except Exception as exc:
            self.last_error = f"Gemini suggest error: {exc}"
            return None

    VALID_INTENTS = (
        "Escalation",
        "Status Request",
        "Follow-up",
        "Returning Issue",
        "New Issue",
    )

    def analyze_turn(
        self,
        user_message: str,
        customer: Customer,
        active_issue: Optional[Issue],
        tried_steps: list[ResolutionStep],
        previous_messages: Optional[list[Message]] = None,
    ) -> Optional[dict[str, Any]]:
        """One structured call: intent, failed steps, resolved flag, durable fact.

        Returns None on any failure so callers fall back to keyword heuristics.
        """
        if not self._client:
            return None
        try:
            history = "\n".join(
                f"{m.role}: {m.content[:200]}" for m in (previous_messages or [])[-6:]
            ) or "(none)"
            tried = "\n".join(f"- {s.action} [{s.outcome}]" for s in tried_steps) or "- (none)"
            item = (active_issue.item_name if active_issue else "") or customer.product_version
            prompt = (
                "Analyze the latest shopper message for a customer-support memory system. "
                "Return JSON with keys:\n"
                f'- "intent": one of {list(self.VALID_INTENTS)} (Escalation = wants a refund, a human or a manager; '
                "Status Request = asks for an update; Follow-up = reports an outcome or address change; "
                "Returning Issue = continues an ongoing problem; New Issue = first report)\n"
                '- "failed_steps": list of short imperative troubleshooting actions the shopper says they ALREADY '
                "tried that did NOT work (empty if none; never include steps that worked or that we merely suggested)\n"
                '- "resolved": true only if the shopper confirms their problem is now fixed\n'
                '- "durable_fact": one compact fact (max 18 words) worth remembering, or null. '
                "Never include passwords, card numbers or CVVs.\n\n"
                f"Product: {item}\nSteps already on record:\n{tried}\n"
                f"Recent chat:\n{history}\n"
                f'Latest shopper message: "{user_message}"'
            )
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            data = json.loads((getattr(response, "text", None) or "").strip())
            if not isinstance(data, dict):
                return None
            intent = data.get("intent")
            failed = data.get("failed_steps")
            fact = data.get("durable_fact")
            self.last_error = None
            return {
                "intent": intent if intent in self.VALID_INTENTS else None,
                "failed_steps": [
                    str(x).strip()[:80] for x in failed if str(x).strip()
                ] if isinstance(failed, list) else [],
                "resolved": bool(data.get("resolved")),
                "durable_fact": str(fact).strip() if isinstance(fact, str) and fact.strip() else None,
            }
        except Exception as exc:
            self.last_error = f"Gemini analyze error: {exc}"
            return None

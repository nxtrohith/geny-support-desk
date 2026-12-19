"""Thin Hindsight Cloud memory adapter for ShopEase Help Center.

Uses the official `hindsight-client` SDK against Hindsight Cloud
(`https://api.hindsight.ai`). Each shopper gets an isolated memory
bank (`{prefix}-{customer_id}`) so facts never leak across customers.

If `HINDSIGHT_API_KEY` is missing or a network call fails, every method fails
softly and reports `last_error` so `SupportAgentService` falls back cleanly to
the in-memory store without breaking the demo.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Optional

from src.models import MemoryCategory, MemoryItem, MemorySource

_PLACEHOLDER_PREFIXES = ("your_", "replace_", "changeme")

_VALID_CATEGORIES: set[str] = {
    "Order & Product",
    "Preference",
    "Issue History",
    "Failed Fix",
    "Verified Resolution",
    "Constraint",
}

_VALID_SOURCES: set[str] = {
    "You shared",
    "Confirmed result",
    "Order record",
    "Support note",
}


def _clean_env(name: str, default: str = "") -> str:
    value = os.getenv(name, default).strip()
    if value.lower().startswith(_PLACEHOLDER_PREFIXES):
        return ""
    return value


def _with_retry(fn: Any, attempts: int = 2) -> Any:
    """Call fn(); retry once on transient failure."""
    last: Optional[Exception] = None
    for _ in range(attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
    assert last is not None
    raise last


def _extract_score(raw_scores: Any, fallback: float = 0.88) -> float:
    if isinstance(raw_scores, dict) and raw_scores:
        numeric = [float(v) for v in raw_scores.values() if isinstance(v, (int, float))]
        if numeric:
            best = max(numeric)
            if 0.0 <= best <= 1.0:
                return round(best, 2)
            return round(min(max(best, 0.5), 0.99), 2)
    return fallback


class HindsightCloudAdapter:
    """Per-customer Hindsight Cloud wrapper with graceful mock fallback."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        bank_prefix: Optional[str] = None,
        timeout: float = 15.0,
    ) -> None:
        self.api_key = (
            api_key if api_key is not None else _clean_env("HINDSIGHT_API_KEY")
        ).strip()
        self.base_url = (
            base_url
            or _clean_env("HINDSIGHT_BASE_URL", "https://api.hindsight.ai")
            or "https://api.hindsight.ai"
        ).rstrip("/")
        self.bank_prefix = (
            bank_prefix or _clean_env("HINDSIGHT_BANK_PREFIX", "shopease-demo") or "shopease-demo"
        )
        self.timeout = timeout
        self.last_error: Optional[str] = None
        self._seeded_customers: set[str] = set()
        self._client: Any = None

        if self.api_key:
            try:
                from hindsight_client import Hindsight

                self._client = Hindsight(
                    base_url=self.base_url,
                    api_key=self.api_key,
                    timeout=self.timeout,
                )
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                self.last_error = f"Hindsight init failed: {exc}"
                self._client = None

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    @property
    def status_label(self) -> str:
        if self.is_configured and not self.last_error:
            return "Hindsight Cloud Live"
        if self.is_configured and self.last_error:
            return "Hindsight Fallback (check key/network)"
        return "Local Mock (no HINDSIGHT_API_KEY)"

    def bank_id_for(self, customer_id: str) -> str:
        safe_id = "".join(c if c.isalnum() or c in "-_" else "-" for c in customer_id)
        return f"{self.bank_prefix}-{safe_id}"

    def reset_seed_cache(self) -> None:
        self._seeded_customers.clear()

    def ensure_seeded(self, customer_id: str, memories: list[MemoryItem]) -> bool:
        """Seed starter memories for a shopper once per session (idempotent by document_id)."""
        if not self._client or customer_id in self._seeded_customers:
            return False

        ok = True
        for mem in memories:
            if mem.superseded:
                continue
            if not self.retain_memory(customer_id, mem):
                ok = False
                break

        if ok:
            self._seeded_customers.add(customer_id)
        return ok

    def retain_memory(self, customer_id: str, memory: MemoryItem) -> bool:
        """Store one compact, durable memory fact in the shopper's Hindsight bank."""
        if not self._client:
            return False

        bank_id = self.bank_id_for(customer_id)
        metadata: dict[str, str] = {
            "memory_id": memory.id,
            "customer_id": customer_id,
            "category": memory.category,
            "source": memory.source,
            "timestamp": memory.timestamp,
        }
        if memory.issue_id:
            metadata["issue_id"] = memory.issue_id

        tags = [
            f"category:{memory.category.lower().replace(' ', '_')}",
            f"source:{memory.source.lower().replace(' ', '_')}",
        ]
        if memory.issue_id:
            tags.append(f"issue:{memory.issue_id}")

        try:
            _with_retry(
                lambda: self._client.retain(
                    bank_id=bank_id,
                    content=memory.content,
                    context=f"ShopEase customer support ({memory.category})",
                    document_id=memory.id,
                    metadata=metadata,
                    tags=tags,
                )
            )
            self.last_error = None
            return True
        except Exception as exc:
            self.last_error = f"Hindsight retain error: {exc}"
            return False

    def recall_memories(
        self,
        customer_id: str,
        query: str,
        issue_id: Optional[str] = None,
        max_results: int = 5,
    ) -> Optional[list[MemoryItem]]:
        """Recall relevant memories from Hindsight Cloud, or return None on fallback."""
        if not self._client:
            return None

        bank_id = self.bank_id_for(customer_id)
        try:
            response = _with_retry(
                lambda: self._client.recall(
                    bank_id=bank_id,
                    query=query,
                    budget="low",
                    max_tokens=1500,
                )
            )
            self.last_error = None
            results = getattr(response, "results", None) or []
            items: list[MemoryItem] = []

            for idx, r in enumerate(results[:max_results]):
                meta = getattr(r, "metadata", None) or {}
                raw_cat = meta.get("category", "Issue History")
                category: MemoryCategory = (
                    raw_cat if raw_cat in _VALID_CATEGORIES else "Issue History"  # type: ignore[assignment]
                )
                raw_src = meta.get("source", "Support note")
                source: MemorySource = (
                    raw_src if raw_src in _VALID_SOURCES else "Support note"  # type: ignore[assignment]
                )
                timestamp = (
                    meta.get("timestamp")
                    or getattr(r, "mentioned_at", None)
                    or datetime.now().strftime("%Y-%m-%d %H:%M")
                )
                if not isinstance(timestamp, str):
                    timestamp = str(timestamp)[:16]
                mem_id = meta.get("memory_id") or getattr(r, "id", None) or f"HS-{idx + 1}"
                score = _extract_score(getattr(r, "scores", None), fallback=round(0.95 - idx * 0.04, 2))
                text = (getattr(r, "text", None) or "").strip()
                if not text:
                    continue

                items.append(
                    MemoryItem(
                        id=str(mem_id),
                        customer_id=customer_id,
                        category=category,
                        content=text,
                        source=source,
                        timestamp=timestamp,
                        issue_id=meta.get("issue_id") or issue_id,
                        relevance_score=score,
                        superseded=False,
                        is_new=False,
                    )
                )

            return items
        except Exception as exc:
            self.last_error = f"Hindsight recall error: {exc}"
            return None

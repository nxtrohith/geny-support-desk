"""Detect troubleshooting steps a shopper reports as NOT working.

Regex-based fallback used when Gemini analysis is unavailable, plus fuzzy
matching helpers that keep recorded steps/memories deduplicated.
"""

from __future__ import annotations

import re
from typing import Optional

# Known troubleshooting steps: (key, human-readable action, pattern)
KNOWN_STEPS: list[tuple[str, str, re.Pattern[str]]] = [
    ("factory_reset", "Factory reset", re.compile(r"factory reset|hard reset|reset(?:ting)? (?:the |my )?(?:case|buds|earbuds|headphones|device)", re.I)),
    ("cable", "Charge with a different USB-C cable and wall adapter", re.compile(r"(?:different|another|new|other)\s+(?:usb[- ]?c\s+)?(?:cable|charger|adapter)|usb[- ]?c cable|wall adapter", re.I)),
    ("restart", "Restart / power-cycle the device", re.compile(r"restart|reboot|power[- ]cycle|turn(?:ed|ing)? (?:it )?off and (?:back )?on", re.I)),
    ("repair", "Unpair and re-pair over Bluetooth", re.compile(r"re-?pair|unpair|forget(?:ting)? (?:the |my )?device|remov(?:e|ed|ing) (?:it )?from bluetooth", re.I)),
    ("firmware", "Firmware / companion-app update", re.compile(r"firmware|update(?:d)? (?:the )?app|companion app", re.I)),
    ("pins", "Clean charging-case gold pins", re.compile(r"(?:clean(?:ed|ing)?|wip(?:e|ed|ing)) (?:the )?(?:charging |gold )?pins|gold pins", re.I)),
    ("reservoir", "Check water reservoir for cracks", re.compile(r"reservoir|water tank|cracks?\b", re.I)),
    ("gasket", "Reseat silicone valve gasket", re.compile(r"gasket|valve", re.I)),
    ("rinse", "Run a rinse / descale cycle", re.compile(r"rinse|descal|flush|vinegar", re.I)),
]

FAILURE_CUE = re.compile(
    r"(?:did(?:n't| not)|does(?:n't| not)|do(?:n't| not)|won't|will not|never)\s+(?:\w+\s+)?(?:work|help|fix|solve|change)"
    r"|not\s+work(?:ed|ing)"
    r"|no\s+(?:luck|help|effect|change|difference|improvement)"
    r"|neither|none of (?:them|those|these)|nothing (?:worked|helped|changed)"
    r"|still\s+(?:not|no|broken|dead|leak\w*|fail\w*|won't|doesn't|isn't|can't)"
    r"|\bfailed\b|made no difference|flopped",
    re.I,
)

_STOPWORDS = {
    "the", "a", "an", "to", "of", "and", "or", "with", "on", "in", "it", "my",
    "your", "try", "tried", "trying", "did", "do", "run", "ran", "using", "use",
}


def step_key(action: str) -> Optional[str]:
    """Map a free-text step description to a known-step key (if any)."""
    for key, _label, pattern in KNOWN_STEPS:
        if pattern.search(action):
            return key
    return None


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w[:5] for w in words if w not in _STOPWORDS and len(w) > 2}


def same_step(a: str, b: str) -> bool:
    """Fuzzy equality: same known-step key, identical text, or high token overlap."""
    if a.strip().lower() == b.strip().lower():
        return True
    ka, kb = step_key(a), step_key(b)
    if ka is not None and ka == kb:
        return True
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= 0.6


def detect_failed_steps(message: str) -> list[tuple[str, Optional[str], str]]:
    """Return ``(action, key, source_sentence)`` for steps the shopper says failed.

    A step counts as failed when a failure cue appears in the same sentence as
    the step, or in a following sentence that refers back to the previous step(s).
    """
    results: list[tuple[str, Optional[str], str]] = []
    seen: set[str] = set()
    last_steps: list[tuple[str, str]] = []
    for sentence in re.split(r"(?<=[.!?;])\s+|\n+", message):
        sentence = sentence.strip()
        if not sentence:
            continue
        steps = [(k, label) for k, label, pat in KNOWN_STEPS if pat.search(sentence)]
        if FAILURE_CUE.search(sentence):
            for key, label in steps or last_steps:
                if key not in seen:
                    seen.add(key)
                    results.append((label, key, sentence))
        if steps:
            last_steps = steps
    return results

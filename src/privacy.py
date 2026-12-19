"""Privacy guardrail: detect secrets that must never be stored in memory."""

from __future__ import annotations

import re

_CARD_RUN = re.compile(r"(?<![\w-])(?:\d[ -]?){13,19}(?![\w-])")

# Credentials-style assignments such as "password: hunter2" or "cvv=123".
SENSITIVE_PATTERNS = [
    re.compile(r"(?i)(?:password|passwd|api[_-]?key|secret[_-]?token|cvv)\s*[:=]\s*\S+"),
]


def _luhn_ok(digits: str) -> bool:
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def contains_sensitive(text: str) -> bool:
    """True if text holds a Luhn-valid card number or a credential assignment."""
    for match in _CARD_RUN.finditer(text):
        digits = re.sub(r"\D", "", match.group())
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            return True
    return any(pat.search(text) for pat in SENSITIVE_PATTERNS)

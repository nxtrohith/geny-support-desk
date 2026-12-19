"""Design system for the ShopEase Help Center: CSS and HTML card helpers.

Theme tokens (colors, fonts, radii) live in `.streamlit/config.toml`; this module
adds the product-style cards, badges and workflow stepper that Streamlit has no
native element for. All dynamic text is HTML-escaped.
"""

from __future__ import annotations

import html
from typing import Any, Optional

import streamlit as st

from src.models import MemoryItem, ResolutionStep


CUSTOM_CSS = """
<style>
/* ---------- Page ---------- */
.block-container { max-width: 1440px; }

/* ---------- Hero ---------- */
.hero {
    background: linear-gradient(120deg, #1E1B4B 0%, #3730A3 45%, #6D28D9 100%);
    border-radius: 18px;
    padding: 0.8rem 1.3rem;
    color: #FFFFFF;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
    box-shadow: 0 10px 30px rgba(55, 48, 163, 0.22);
    margin-bottom: 1rem;
}
.hero-left { display: flex; align-items: center; gap: 0.9rem; }
.hero-logo {
    width: 46px; height: 46px; border-radius: 13px;
    background: rgba(255,255,255,0.16);
    border: 1px solid rgba(255,255,255,0.28);
    display: flex; align-items: center; justify-content: center;
    font-size: 1.45rem;
}
.hero-title { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.2; }
.hero-sub { font-size: 0.86rem; color: #C7D2FE; margin-top: 0.1rem; }
.hero-chips { display: flex; gap: 0.45rem; flex-wrap: wrap; }
.hero-chip {
    display: inline-flex; align-items: center; gap: 0.4rem;
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.22);
    padding: 0.28rem 0.7rem; border-radius: 999px;
    font-size: 0.76rem; font-weight: 600; color: #FFFFFF; white-space: nowrap;
}
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot-on { background: #34D399; box-shadow: 0 0 0 3px rgba(52,211,153,0.25); }
.dot-off { background: #94A3B8; }
.dot-warn { background: #FBBF24; }

/* ---------- Sidebar ---------- */
.brand-box { padding: 0.2rem 0 0.9rem 0; margin-bottom: 0.4rem; border-bottom: 1px solid #334155; }
.brand-row { display: flex; align-items: center; gap: 0.6rem; }
.brand-mark {
    width: 34px; height: 34px; border-radius: 10px;
    background: linear-gradient(135deg, #6366F1, #8B5CF6);
    display: flex; align-items: center; justify-content: center; font-size: 1.05rem;
}
.brand-title { font-size: 1.15rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.02em; line-height: 1.1; }
.brand-accent { color: #A5B4FC; }
.brand-subtitle { font-size: 0.74rem; color: #94A3B8; margin-top: 0.1rem; }

.sb-kicker {
    font-size: 0.7rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.08em; color: #94A3B8; margin: 1rem 0 0.4rem 0;
}
.profile-card {
    background: #1E293B; border: 1px solid #334155; border-radius: 12px;
    padding: 0.75rem 0.85rem; margin: 0.5rem 0 0.4rem 0; font-size: 0.8rem; color: #CBD5E1;
}
.profile-header { display: flex; align-items: center; gap: 0.65rem; margin-bottom: 0.5rem; }
.avatar-circle {
    width: 38px; height: 38px; border-radius: 50%;
    background: linear-gradient(135deg, #6366F1, #8B5CF6);
    color: #FFFFFF; font-weight: 700; font-size: 0.85rem;
    display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.profile-name { font-weight: 700; color: #F8FAFC; font-size: 0.92rem; }
.profile-email { color: #A5B4FC; font-size: 0.75rem; word-break: break-all; }
.profile-meta-row { margin: 0.2rem 0; line-height: 1.35; }
.profile-meta-label { color: #94A3B8; font-weight: 600; }
.mode-card {
    border-radius: 12px; padding: 0.7rem 0.85rem; font-size: 0.78rem; line-height: 1.4; margin-top: 0.35rem;
}
.mode-card-on { background: rgba(16,185,129,0.12); border: 1px solid rgba(52,211,153,0.4); color: #A7F3D0; }
.mode-card-off { background: rgba(148,163,184,0.12); border: 1px solid #475569; color: #CBD5E1; }
.mode-card strong { display: block; font-size: 0.82rem; margin-bottom: 0.1rem; }

/* ---------- Main-area building blocks ---------- */
.section-kicker {
    font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.07em; color: #475569; margin: 0.9rem 0 0.45rem 0;
}
.panel-title { font-size: 1.05rem; font-weight: 700; color: #0F172A; margin: 0; letter-spacing: -0.01em; }
.panel-sub { font-size: 0.82rem; color: #64748B; margin: 0.1rem 0 0.7rem 0; }

.gsd-card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
    padding: 0.9rem 1.1rem; margin-bottom: 0.75rem;
    box-shadow: 0 1px 3px rgba(15,23,42,0.05);
}
.gsd-card-muted {
    background: #F8FAFC; border: 1px dashed #CBD5E1; border-radius: 12px;
    padding: 0.9rem 1rem; margin-bottom: 0.6rem; color: #475569;
    font-size: 0.86rem; line-height: 1.5;
}
.chat-head-title { font-size: 1.02rem; font-weight: 700; color: #0F172A; }
.chat-head-sub { font-size: 0.83rem; color: #475569; margin-top: 0.25rem; }
.chat-empty {
    background: linear-gradient(135deg, #EEF2FF 0%, #F5F3FF 100%);
    border: 1px solid #E0E7FF; border-radius: 14px;
    padding: 1.1rem 1.2rem; margin-top: 0.6rem; color: #1E1B4B; font-size: 0.9rem; line-height: 1.55;
}

/* Context strip under the greeting */
.greet-row { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem 1rem; flex-wrap: wrap; margin-bottom: 0.2rem; }
.ctx-row { display: flex; gap: 0.45rem; flex-wrap: wrap; }
.ctx-chip {
    display: inline-flex; align-items: center; gap: 0.35rem;
    background: #FFFFFF; border: 1px solid #E2E8F0; color: #334155;
    padding: 0.25rem 0.65rem; border-radius: 999px; font-size: 0.78rem; font-weight: 500;
}
.greeting { font-size: 1.55rem; font-weight: 800; color: #0F172A; letter-spacing: -0.025em; margin: 0; }
.greeting-sub { font-size: 0.92rem; color: #64748B; margin: 0.15rem 0 0 0; }

/* ---------- Onboarding ---------- */
.onb-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.8rem; margin: 0.4rem 0 1.1rem 0; }
.onb-card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
    padding: 1rem 1rem 1.05rem 1rem; box-shadow: 0 1px 3px rgba(15,23,42,0.05);
}
.onb-num {
    width: 28px; height: 28px; border-radius: 50%; background: #EEF2FF; color: #4338CA;
    font-weight: 800; font-size: 0.82rem; display: flex; align-items: center; justify-content: center;
    margin-bottom: 0.55rem;
}
.onb-title { font-weight: 700; color: #0F172A; font-size: 0.95rem; margin-bottom: 0.2rem; }
.onb-text { font-size: 0.82rem; color: #64748B; line-height: 1.45; }
.cta-card {
    background: #FFFFFF; border: 1px solid #C7D2FE; border-left: 4px solid #4F46E5;
    border-radius: 14px; padding: 1rem 1.2rem; color: #1E293B; font-size: 0.9rem; line-height: 1.55;
}

/* ---------- Workflow stepper ---------- */
.workflow-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.45rem; margin: 0.2rem 0 0.9rem 0; }
.wf-step {
    position: relative; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px;
    padding: 0.6rem 0.45rem 0.55rem 0.45rem; text-align: center; color: #64748B;
}
.wf-badge {
    width: 24px; height: 24px; border-radius: 50%; margin: 0 auto 0.3rem auto;
    background: #E2E8F0; color: #475569; font-weight: 800; font-size: 0.72rem;
    display: flex; align-items: center; justify-content: center;
}
.wf-step-active { background: #ECFDF5; border-color: #6EE7B7; color: #065F46; }
.wf-step-active .wf-badge { background: #10B981; color: #FFFFFF; }
.wf-step-warn { background: #FFFBEB; border-color: #FCD34D; color: #92400E; }
.wf-step-warn .wf-badge { background: #F59E0B; color: #FFFFFF; }
.wf-step-off { background: #F1F5F9; border-style: dashed; border-color: #CBD5E1; color: #94A3B8; }
.wf-num { display: block; font-weight: 700; font-size: 0.76rem; line-height: 1.15; }
.wf-label { display: block; font-weight: 500; font-size: 0.7rem; line-height: 1.2; margin-top: 0.1rem; }

/* ---------- Badges ---------- */
.badge {
    display: inline-flex; align-items: center; gap: 0.25rem;
    padding: 0.16rem 0.6rem; border-radius: 999px;
    font-size: 0.72rem; font-weight: 600; line-height: 1.35; white-space: nowrap;
}
.badge-open { background: #DBEAFE; color: #1D4ED8; }
.badge-resolved { background: #DCFCE7; color: #15803D; }
.badge-escalated { background: #FEE2E2; color: #B91C1C; }
.badge-failed { background: #FEE2E2; color: #B91C1C; }
.badge-worked { background: #DCFCE7; color: #15803D; }
.badge-pending { background: #FEF3C7; color: #B45309; }
.badge-memory-on { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
.badge-memory-off { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }
.badge-neutral { background: #F1F5F9; color: #334155; }
.badge-category { background: #EEF2FF; color: #3730A3; }
.badge-new { background: #D1FAE5; color: #065F46; }

/* ---------- Memory + step cards ---------- */
.mem-card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #6366F1;
    border-radius: 12px; padding: 0.65rem 0.85rem; margin-bottom: 0.55rem; font-size: 0.84rem;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
}
.mem-card-new { background: #F0FDF4; border-color: #BBF7D0; border-left-color: #16A34A; }
.mem-card-failed { border-left-color: #DC2626; }
.mem-card-header { display: flex; justify-content: space-between; align-items: center; gap: 0.4rem; margin-bottom: 0.35rem; flex-wrap: wrap; }
.mem-score { font-size: 0.71rem; color: #475569; font-weight: 600; }
.mem-bar { height: 3px; background: #E2E8F0; border-radius: 3px; margin: 0.1rem 0 0.45rem 0; overflow: hidden; }
.mem-bar > span { display: block; height: 100%; background: linear-gradient(90deg, #6366F1, #8B5CF6); }
.mem-body { color: #0F172A; line-height: 1.45; }
.mem-meta { font-size: 0.72rem; color: #64748B; margin-top: 0.35rem; }

.step-row {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
    padding: 0.6rem 0.8rem; margin-bottom: 0.45rem; font-size: 0.84rem;
}
.step-row-failed { background: #FEF2F2; border-color: #FECACA; }
.step-row-worked { background: #F0FDF4; border-color: #BBF7D0; }
.step-row-pending { background: #FFFBEB; border-color: #FDE68A; }
.step-top { display: flex; justify-content: space-between; align-items: center; gap: 0.4rem; flex-wrap: wrap; margin-bottom: 0.2rem; }
.step-action { font-weight: 600; color: #0F172A; }
.step-notes { color: #475569; font-size: 0.78rem; margin-top: 0.2rem; }
.step-time { font-size: 0.71rem; color: #64748B; }

/* ---------- Handoff ---------- */
.escalation-card {
    background: #EEF2FF; border: 1px solid #C7D2FE; border-left: 4px solid #4F46E5;
    border-radius: 14px; padding: 0.95rem 1.05rem; margin-bottom: 0.75rem;
    font-size: 0.86rem; color: #1E293B; line-height: 1.5;
}
.escalation-top { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.45rem; }
.escalation-title { font-size: 0.95rem; font-weight: 700; color: #312E81; }
.escalation-card ul { margin: 0.2rem 0 0 1.15rem; padding: 0; }
.escalation-card li { margin-bottom: 0.2rem; }
.escalation-block { margin-bottom: 0.45rem; }

/* ---------- Chat message footer ---------- */
.msg-meta-bar {
    display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap;
    margin-top: 0.35rem; font-size: 0.72rem; color: #64748B;
}

/* ---------- Orders ---------- */
.order-title { font-weight: 700; font-size: 1rem; color: #0F172A; }
.order-head { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.3rem; }
.order-meta { font-size: 0.82rem; color: #475569; margin-bottom: 0.3rem; }
.order-summary { font-size: 0.87rem; color: #0F172A; margin-bottom: 0.3rem; }
.order-foot { font-size: 0.78rem; color: #64748B; }

/* ---------- Responsive ---------- */
@media (max-width: 1100px) {
    .onb-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 720px) {
    .onb-grid { grid-template-columns: 1fr; }
    .workflow-strip { grid-template-columns: repeat(2, 1fr); }
    .hero { padding: 1rem; }
}
</style>
"""


def inject_styles() -> None:
    st.html(CUSTOM_CSS)


# ---------------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------------
def kicker(text: str) -> str:
    return f'<div class="section-kicker">{html.escape(text)}</div>'


def sidebar_kicker(text: str) -> str:
    return f'<div class="sb-kicker">{html.escape(text)}</div>'


def hero_html(status: dict[str, Any], memory_enabled: bool) -> str:
    """Top banner with product name and live backend status chips."""

    def chip(label: str, live: bool, configured: bool, tip: str) -> str:
        dot = "dot-on" if live else ("dot-warn" if configured else "dot-off")
        state = "Live" if live else ("Degraded" if configured else "Offline demo")
        return (
            f'<span class="hero-chip" title="{html.escape(tip)}">'
            f'<span class="dot {dot}"></span>{html.escape(label)}: {state}</span>'
        )

    mem_chip = (
        '<span class="hero-chip"><span class="dot dot-on"></span>Memory ON</span>'
        if memory_enabled
        else '<span class="hero-chip"><span class="dot dot-off"></span>Memory OFF</span>'
    )
    return (
        '<div class="hero">'
        '  <div class="hero-left">'
        '    <div class="hero-logo">🛍️</div>'
        '    <div>'
        '      <div class="hero-title">ShopEase Help Center</div>'
        '      <div class="hero-sub">Support that remembers you · powered by Hindsight memory</div>'
        '    </div>'
        '  </div>'
        '  <div class="hero-chips">'
        f'    {mem_chip}'
        f'    {chip("Hindsight", status["hindsight_live"], status["hindsight_configured"], status["hindsight_label"])}'
        f'    {chip("Gemini", status["llm_live"], status["llm_configured"], status["llm_label"])}'
        '  </div>'
        '</div>'
    )


def onboarding_html() -> str:
    cards = [
        ("1", "Create a shopper", "Use the “New customer” form in the left sidebar. Add a name, product and order ID."),
        ("2", "Report a problem", "Chat about a product issue. The agent saves failed fixes and key facts as memories."),
        ("3", "Compare memory", "Flip “Remember my history” off in the sidebar and ask again to see a forgetful bot."),
        ("4", "See it recall", "Start a new chat with memory on. The agent recalls the order and skips failed steps."),
    ]
    items = "".join(
        f'<div class="onb-card"><div class="onb-num">{n}</div>'
        f'<div class="onb-title">{html.escape(t)}</div><div class="onb-text">{html.escape(d)}</div></div>'
        for n, t, d in cards
    )
    return f'<div class="onb-grid">{items}</div>'


def profile_card_html(name: str, email: str, initials: str, product: str, context: str) -> str:
    return (
        '<div class="profile-card">'
        '  <div class="profile-header">'
        f'    <div class="avatar-circle">{html.escape(initials)}</div>'
        f'    <div><div class="profile-name">{html.escape(name)}</div>'
        f'    <div class="profile-email">{html.escape(email)}</div></div>'
        '  </div>'
        f'  <div class="profile-meta-row"><span class="profile-meta-label">Product:</span> {html.escape(product)}</div>'
        f'  <div class="profile-meta-row"><span class="profile-meta-label">Context:</span> {html.escape(context)}</div>'
        '</div>'
    )


def mode_card_html(memory_enabled: bool) -> str:
    if memory_enabled:
        return (
            '<div class="mode-card mode-card-on"><strong>Memory ON</strong>'
            'Recalls your history, skips failed fixes and saves new facts.</div>'
        )
    return (
        '<div class="mode-card mode-card-off"><strong>Memory OFF</strong>'
        'Stateless chatbot: nothing recalled, nothing saved.</div>'
    )


def status_badge(status: str) -> str:
    label_map = {
        "Open": "In Progress",
        "Resolved": "Resolved",
        "Escalated": "With Specialist",
        "Active": "Active",
        "Closed": "Finished",
        "Pending Handoff": "In Review",
        "Assigned": "Specialist Assigned",
    }
    cls_map = {
        "Open": "badge-open",
        "Resolved": "badge-resolved",
        "Escalated": "badge-escalated",
        "Active": "badge-open",
        "Closed": "badge-neutral",
        "Pending Handoff": "badge-pending",
        "Assigned": "badge-open",
    }
    cls = cls_map.get(status, "badge-neutral")
    label = html.escape(label_map.get(status, status))
    return f'<span class="badge {cls}">{label}</span>'


def workflow_strip_html(
    memory_enabled: bool,
    recalled_count: int,
    failed_count: int,
    saved_count: int,
    has_messages: bool,
) -> str:
    """Render the 4-step workflow stepper showing live memory status."""

    def step(cls: str, glyph: str, title: str, sub: str) -> str:
        return (
            f'<div class="wf-step {cls}"><span class="wf-badge">{glyph}</span>'
            f'<span class="wf-num">{html.escape(title)}</span>'
            f'<span class="wf-label">{html.escape(sub)}</span></div>'
        )

    if not memory_enabled:
        return (
            '<div class="workflow-strip">'
            + step("wf-step-off", "1", "Recall", "Skipped")
            + step("wf-step-off", "2", "Skip failed", "Disabled")
            + step("wf-step-warn", "3", "Reply", "Starts fresh")
            + step("wf-step-off", "4", "Remember", "Paused")
            + "</div>"
        )

    recall_sub = f"{recalled_count} recalled" if recalled_count else ("Ready" if not has_messages else "0 matched")
    skip_sub = f"{failed_count} skipped" if failed_count else "Nothing failed"
    save_sub = f"{saved_count} saved" if saved_count else "Watching"
    recall_cls = "wf-step-active" if recalled_count or not has_messages else ""
    skip_cls = "wf-step-active" if failed_count else ""
    save_cls = "wf-step-active" if saved_count else ""

    return (
        '<div class="workflow-strip">'
        + step(recall_cls, "✓" if recall_cls else "1", "Recall", recall_sub)
        + step(skip_cls, "✓" if skip_cls else "2", "Skip failed", skip_sub)
        + step("wf-step-active", "✓", "Reply", "Personalized")
        + step(save_cls, "✓" if save_cls else "4", "Remember", save_sub)
        + "</div>"
    )


def memory_card_html(mem: MemoryItem, highlight_new: bool = False) -> str:
    extra_cls = ""
    if highlight_new or mem.is_new:
        extra_cls = " mem-card-new"
    elif mem.category == "Failed Fix":
        extra_cls = " mem-card-failed"

    cat_cls = (
        "badge-failed"
        if mem.category == "Failed Fix"
        else ("badge-worked" if mem.category == "Verified Resolution" else "badge-category")
    )
    new_pill = '<span class="badge badge-new">NEW</span>' if (highlight_new or mem.is_new) else ""
    score_pct = max(0, min(100, int(round(mem.relevance_score * 100))))

    return (
        f'<div class="mem-card{extra_cls}">'
        f'  <div class="mem-card-header">'
        f'    <div><span class="badge {cat_cls}">{html.escape(mem.category)}</span> {new_pill}</div>'
        f'    <span class="mem-score">{score_pct}% match</span>'
        f'  </div>'
        f'  <div class="mem-bar"><span style="width:{score_pct}%"></span></div>'
        f'  <div class="mem-body">{html.escape(mem.content)}</div>'
        f'  <div class="mem-meta">{html.escape(mem.source)} · {html.escape(mem.timestamp)}</div>'
        f'</div>'
    )


def step_row_html(step: ResolutionStep) -> str:
    row_cls = {
        "Failed": "step-row-failed",
        "Worked": "step-row-worked",
        "Pending": "step-row-pending",
    }.get(step.outcome, "")

    badge_cls = {
        "Failed": "badge-failed",
        "Worked": "badge-worked",
        "Pending": "badge-pending",
    }.get(step.outcome, "badge-neutral")

    label = {
        "Failed": "Didn't work · skipped",
        "Worked": "Worked",
        "Pending": "Trying next",
    }.get(step.outcome, step.outcome)

    notes_html = f'<div class="step-notes">{html.escape(step.notes)}</div>' if step.notes else ""

    return (
        f'<div class="step-row {row_cls}">'
        f'  <div class="step-top">'
        f'    <span class="badge {badge_cls}">{html.escape(label)}</span>'
        f'    <span class="step-time">{html.escape(step.created_at)}</span>'
        f'  </div>'
        f'  <div class="step-action">{html.escape(step.action)}</div>'
        f'  {notes_html}'
        f'</div>'
    )


def optional_text(value: Optional[str]) -> str:
    return html.escape(value) if value else ""

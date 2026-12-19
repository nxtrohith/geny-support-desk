"""Warm, shopper-friendly CSS styling and HTML card helpers for ShopEase Support."""

from __future__ import annotations

import html
import streamlit as st

from src.models import MemoryItem, ResolutionStep


CUSTOM_CSS = """
<style>
/* Global layout */
.block-container {
    padding-top: 1.35rem;
    padding-bottom: 2rem;
    max-width: 1400px;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E5E7EB;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1.1rem;
}

/* Brand header */
.brand-box {
    padding: 0.25rem 0 0.85rem 0;
    border-bottom: 1px solid #E5E7EB;
    margin-bottom: 0.9rem;
}
.brand-title {
    font-size: 1.3rem;
    font-weight: 800;
    color: #0F172A;
    letter-spacing: -0.02em;
    margin: 0;
}
.brand-accent {
    color: #2563EB;
}
.brand-subtitle {
    font-size: 0.8rem;
    color: #64748B;
    margin-top: 0.15rem;
}

/* Cards */
.gsd-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
    padding: 0.95rem 1.1rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}
.gsd-card-muted {
    background: #F8FAFC;
    border: 1px dashed #CBD5E1;
    border-radius: 12px;
    padding: 0.95rem 1.05rem;
    margin-bottom: 0.65rem;
    color: #475569;
    font-size: 0.88rem;
    line-height: 1.45;
}

/* Shopper profile card in sidebar */
.profile-card {
    background: linear-gradient(135deg, #F8FAFC 0%, #EFF6FF 100%);
    border: 1px solid #DBEAFE;
    border-radius: 12px;
    padding: 0.8rem 0.9rem;
    margin-top: 0.4rem;
    margin-bottom: 0.8rem;
    font-size: 0.82rem;
    color: #334155;
}
.profile-header {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    margin-bottom: 0.5rem;
}
.avatar-circle {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #2563EB;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 0.85rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.profile-meta-row {
    margin: 0.2rem 0;
    line-height: 1.35;
}
.profile-meta-label {
    color: #64748B;
    font-weight: 600;
}

/* 4-step live workflow strip */
.workflow-strip {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.4rem;
    margin-bottom: 0.85rem;
}
.wf-step {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.5rem 0.4rem;
    text-align: center;
    font-size: 0.74rem;
    color: #64748B;
}
.wf-step-active {
    background: #ECFDF5;
    border: 1px solid #6EE7B7;
    color: #065F46;
}
.wf-step-warn {
    background: #FEF3C7;
    border: 1px solid #FCD34D;
    color: #92400E;
}
.wf-step-off {
    background: #F1F5F9;
    border: 1px dashed #CBD5E1;
    color: #94A3B8;
}
.wf-num {
    font-weight: 800;
    font-size: 0.78rem;
    display: block;
    margin-bottom: 0.1rem;
}
.wf-label {
    font-weight: 600;
    font-size: 0.7rem;
    line-height: 1.15;
}

/* Badges */
.badge {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 600;
    line-height: 1.3;
    white-space: nowrap;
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
.badge-category { background: #EFF6FF; color: #1E40AF; }
.badge-new { background: #D1FAE5; color: #065F46; }

/* Memory cards */
.mem-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-left: 3px solid #2563EB;
    border-radius: 10px;
    padding: 0.65rem 0.85rem;
    margin-bottom: 0.55rem;
    font-size: 0.84rem;
}
.mem-card-new {
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-left: 3px solid #16A34A;
}
.mem-card-failed {
    border-left: 3px solid #DC2626;
}
.mem-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.4rem;
    margin-bottom: 0.3rem;
    flex-wrap: wrap;
}
.mem-meta {
    font-size: 0.72rem;
    color: #64748B;
    margin-top: 0.3rem;
}

/* Already tried step cards */
.step-row {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 0.62rem 0.8rem;
    margin-bottom: 0.5rem;
    font-size: 0.84rem;
}
.step-row-failed {
    background: #FEF2F2;
    border-color: #FECACA;
}
.step-row-worked {
    background: #F0FDF4;
    border-color: #BBF7D0;
}
.step-row-pending {
    background: #FFFBEB;
    border-color: #FDE68A;
}

/* Friendly specialist handoff card */
.escalation-card {
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-left: 4px solid #2563EB;
    border-radius: 12px;
    padding: 0.95rem 1.05rem;
    margin-bottom: 0.75rem;
    font-size: 0.85rem;
    color: #1E293B;
}
.escalation-title {
    font-size: 0.95rem;
    font-weight: 700;
    color: #1E3A8A;
    margin-bottom: 0.35rem;
}

/* Chat message footer */
.msg-meta-bar {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    flex-wrap: wrap;
    margin-top: 0.4rem;
    padding-top: 0.32rem;
    border-top: 1px solid #F1F5F9;
    font-size: 0.72rem;
    color: #64748B;
}

/* Section header label */
.section-kicker {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
    margin: 0.45rem 0 0.45rem 0;
}
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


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
    """Render the 4-step hackathon workflow strip showing live memory status."""
    if not memory_enabled:
        return (
            '<div class="workflow-strip">'
            '  <div class="wf-step wf-step-off"><span class="wf-num">1. Recall</span><span class="wf-label">Skipped</span></div>'
            '  <div class="wf-step wf-step-off"><span class="wf-num">2. Skip Failed</span><span class="wf-label">Disabled</span></div>'
            '  <div class="wf-step wf-step-warn"><span class="wf-num">3. Reply</span><span class="wf-label">Starts Fresh</span></div>'
            '  <div class="wf-step wf-step-off"><span class="wf-num">4. Remember</span><span class="wf-label">Paused</span></div>'
            '</div>'
        )

    recall_sub = f"{recalled_count} recalled" if recalled_count else ("Ready" if not has_messages else "0 matched")
    skip_sub = f"{failed_count} skipped" if failed_count else "Nothing failed"
    save_sub = f"{saved_count} saved" if saved_count else "Watching"
    recall_cls = "wf-step-active" if recalled_count or not has_messages else "wf-step"
    skip_cls = "wf-step-active" if failed_count else "wf-step"
    save_cls = "wf-step-active" if saved_count else "wf-step"

    return (
        '<div class="workflow-strip">'
        f'  <div class="wf-step {recall_cls}"><span class="wf-num">1. Recall</span><span class="wf-label">{html.escape(recall_sub)}</span></div>'
        f'  <div class="wf-step {skip_cls}"><span class="wf-num">2. Skip Failed</span><span class="wf-label">{html.escape(skip_sub)}</span></div>'
        '  <div class="wf-step wf-step-active"><span class="wf-num">3. Reply</span><span class="wf-label">Personalized</span></div>'
        f'  <div class="wf-step {save_cls}"><span class="wf-num">4. Remember</span><span class="wf-label">{html.escape(save_sub)}</span></div>'
        '</div>'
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
    score_pct = int(round(mem.relevance_score * 100))

    return (
        f'<div class="mem-card{extra_cls}">'
        f'  <div class="mem-card-header">'
        f'    <div><span class="badge {cat_cls}">{html.escape(mem.category)}</span> {new_pill}</div>'
        f'    <span style="font-size:0.71rem;color:#64748B;font-weight:600;">{score_pct}% match</span>'
        f'  </div>'
        f'  <div style="color:#0F172A;line-height:1.42;">{html.escape(mem.content)}</div>'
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
        "Failed": "Didn't Work — Skipped",
        "Worked": "Worked!",
        "Pending": "Trying Next",
    }.get(step.outcome, step.outcome)

    notes_html = (
        f'<div style="color:#475569;font-size:0.78rem;margin-top:0.2rem;">{html.escape(step.notes)}</div>'
        if step.notes
        else ""
    )

    return (
        f'<div class="step-row {row_cls}">'
        f'  <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;flex-wrap:wrap;margin-bottom:0.2rem;">'
        f'    <span class="badge {badge_cls}">{html.escape(label)}</span>'
        f'    <span style="font-size:0.71rem;color:#64748B;">{html.escape(step.created_at)}</span>'
        f'  </div>'
        f'  <div style="font-weight:600;color:#0F172A;">{html.escape(step.action)}</div>'
        f'  {notes_html}'
        f'</div>'
    )

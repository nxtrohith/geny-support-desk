"""Clean CSS styling and HTML badge/card helpers for Geny Support Desk."""

from __future__ import annotations

import html
import streamlit as st

from src.models import MemoryItem, ResolutionStep


CUSTOM_CSS = """
<style>
/* Global layout polish */
.block-container {
    padding-top: 1.4rem;
    padding-bottom: 2rem;
    max-width: 1420px;
}

/* Sidebar refinement */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1.2rem;
}

/* Brand header */
.brand-box {
    padding: 0.25rem 0 0.75rem 0;
    border-bottom: 1px solid #E2E8F0;
    margin-bottom: 0.9rem;
}
.brand-title {
    font-size: 1.25rem;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.02em;
    margin: 0;
}
.brand-subtitle {
    font-size: 0.78rem;
    color: #64748B;
    margin-top: 0.15rem;
}

/* Generic subtle cards */
.gsd-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.65rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.gsd-card-muted {
    background: #F8FAFC;
    border: 1px dashed #CBD5E1;
    border-radius: 10px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.65rem;
    color: #475569;
    font-size: 0.86rem;
}

/* Profile card in sidebar */
.profile-card {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.75rem 0.85rem;
    margin-top: 0.35rem;
    margin-bottom: 0.75rem;
    font-size: 0.82rem;
    color: #334155;
}
.profile-header {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    margin-bottom: 0.5rem;
}
.avatar-circle {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: #DBEAFE;
    color: #1D4ED8;
    font-weight: 700;
    font-size: 0.82rem;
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
    font-weight: 500;
}

/* Pills & Badges */
.badge {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    padding: 0.16rem 0.55rem;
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
.badge-severity-critical { background: #991B1B; color: #FFFFFF; }
.badge-severity-high { background: #FEE2E2; color: #B91C1C; }
.badge-severity-medium { background: #FEF3C7; color: #B45309; }
.badge-severity-low { background: #F1F5F9; color: #475569; }

/* Memory item cards */
.mem-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 3px solid #2563EB;
    border-radius: 8px;
    padding: 0.65rem 0.8rem;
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
    margin-top: 0.35rem;
}

/* Troubleshooting step rows */
.step-row {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 0.6rem 0.75rem;
    margin-bottom: 0.5rem;
    font-size: 0.83rem;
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

/* Escalation banner card */
.escalation-card {
    background: #FFF5F5;
    border: 1px solid #FECACA;
    border-left: 4px solid #DC2626;
    border-radius: 10px;
    padding: 0.95rem 1.05rem;
    margin-bottom: 0.85rem;
    font-size: 0.86rem;
    color: #1E293B;
}
.escalation-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: #991B1B;
    margin-bottom: 0.35rem;
}

/* Chat message metadata footer */
.msg-meta-bar {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    flex-wrap: wrap;
    margin-top: 0.45rem;
    padding-top: 0.35rem;
    border-top: 1px solid #F1F5F9;
    font-size: 0.73rem;
    color: #64748B;
}

/* KPI metric card */
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.85rem 1rem;
}
.kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
.kpi-value {
    font-size: 1.7rem;
    font-weight: 700;
    color: #0F172A;
    margin-top: 0.15rem;
    line-height: 1.15;
}

/* Section header label */
.section-kicker {
    font-size: 0.73rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
    margin: 0.4rem 0 0.45rem 0;
}
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def status_badge(status: str) -> str:
    safe = html.escape(status)
    cls_map = {
        "Open": "badge-open",
        "Resolved": "badge-resolved",
        "Escalated": "badge-escalated",
        "Active": "badge-open",
        "Closed": "badge-neutral",
        "Pending Handoff": "badge-escalated",
        "Assigned": "badge-pending",
    }
    cls = cls_map.get(status, "badge-neutral")
    return f'<span class="badge {cls}">{safe}</span>'


def severity_badge(severity: str) -> str:
    safe = html.escape(severity)
    cls_map = {
        "Critical": "badge-severity-critical",
        "High": "badge-severity-high",
        "Medium": "badge-severity-medium",
        "Low": "badge-severity-low",
    }
    cls = cls_map.get(severity, "badge-neutral")
    return f'<span class="badge {cls}">{safe}</span>'


def memory_card_html(mem: MemoryItem, highlight_new: bool = False) -> str:
    extra_cls = ""
    if highlight_new or mem.is_new:
        extra_cls = " mem-card-new"
    elif mem.category == "Failed Fix":
        extra_cls = " mem-card-failed"

    cat_cls = "badge-failed" if mem.category == "Failed Fix" else (
        "badge-worked" if mem.category == "Verified Resolution" else "badge-category"
    )
    new_pill = '<span class="badge badge-new">NEW</span>' if (highlight_new or mem.is_new) else ""
    score_pct = int(round(mem.relevance_score * 100))
    issue_ref = f" · Ticket {html.escape(mem.issue_id)}" if mem.issue_id else ""

    return (
        f'<div class="mem-card{extra_cls}">'
        f'  <div class="mem-card-header">'
        f'    <div><span class="badge {cat_cls}">{html.escape(mem.category)}</span> {new_pill}</div>'
        f'    <span style="font-size:0.72rem;color:#64748B;font-weight:600;">{score_pct}% match</span>'
        f'  </div>'
        f'  <div style="color:#0F172A;line-height:1.4;">{html.escape(mem.content)}</div>'
        f'  <div class="mem-meta">{html.escape(mem.source)}{issue_ref} · {html.escape(mem.timestamp)} · <code>{html.escape(mem.id)}</code></div>'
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
        "Failed": "Failed — Do Not Repeat",
        "Worked": "Worked — Confirmed Fix",
        "Pending": "Pending Verification",
    }.get(step.outcome, step.outcome)

    notes_html = (
        f'<div style="color:#475569;font-size:0.78rem;margin-top:0.25rem;">{html.escape(step.notes)}</div>'
        if step.notes
        else ""
    )

    return (
        f'<div class="step-row {row_cls}">'
        f'  <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;flex-wrap:wrap;margin-bottom:0.25rem;">'
        f'    <span class="badge {badge_cls}">{html.escape(label)}</span>'
        f'    <span style="font-size:0.72rem;color:#64748B;">{html.escape(step.created_at)}</span>'
        f'  </div>'
        f'  <div style="font-weight:600;color:#0F172A;">{html.escape(step.action)}</div>'
        f'  {notes_html}'
        f'  <div style="font-size:0.72rem;color:#64748B;margin-top:0.25rem;">Confirmed by: {html.escape(step.confirmed_by)}</div>'
        f'</div>'
    )


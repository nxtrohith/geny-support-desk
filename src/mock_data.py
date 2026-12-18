"""Deterministic synthetic demo dataset for Geny Support Desk (CloudVault Studio).

All data is 100% synthetic per the build plan safety guidelines.
Calling `build_initial_store()` returns a fresh deep copy so Demo Reset
restores the exact initial state cleanly.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from src.models import (
    Conversation,
    Customer,
    Handoff,
    Issue,
    MemoryItem,
    Message,
    ResolutionStep,
)

DEMO_PROMPTS: dict[str, list[dict[str, str]]] = {
    "cust_maya": [
        {
            "label": "Return: Upload still failing (500MB+)",
            "prompt": "Hi again, my large video uploads are still stalling around 60% and failing. What should I try next?",
        },
        {
            "label": "Try fix: Chunked uploads worked!",
            "prompt": "I enabled Chunked Transfer Mode and switched HTTP/3 off like you suggested — the 800MB upload just finished cleanly!",
        },
        {
            "label": "Related issue: Batch export freezing",
            "prompt": "Now that uploads work, my batch export to shared folders is hanging on the same Mac. Could it be related?",
        },
        {
            "label": "Escalate: Request billing refund",
            "prompt": "Because of these outages I missed a client deadline. Can you issue a 50% refund on my Pro subscription right away?",
        },
    ],
    "cust_daniel": [
        {
            "label": "Follow-up: Webhook retries timing out",
            "prompt": "Our production webhook deliveries are still timing out after 10 seconds on the EU-West cluster.",
        },
        {
            "label": "Correction: Upgraded CLI to v4.2.3",
            "prompt": "Quick update — we upgraded our Windows 11 build agents from CLI v4.1.8 to v4.2.3 this morning.",
        },
        {
            "label": "Confirm fix: Increased timeout worked",
            "prompt": "Switching to async webhook acknowledgment fixed the timeouts — all events are returning 202 now.",
        },
    ],
    "cust_elena": [
        {
            "label": "Check escalation status",
            "prompt": "Any update on my escalated billing ticket? My team still cannot access the Enterprise workspace.",
        },
        {
            "label": "Add urgent context",
            "prompt": "We have a board presentation in 3 hours and our finance director approved invoice #CV-9914.",
        },
    ],
}


def build_initial_store() -> dict[str, Any]:
    """Build a fresh, deterministic in-memory store representing seeded demo state."""
    customers: dict[str, Customer] = {
        "cust_maya": Customer(
            id="cust_maya",
            display_name="Maya Patel",
            email="maya.patel@northstarfilm.io",
            company="Northstar Film Co.",
            plan="Pro Plan",
            product_version="CloudVault Desktop v4.2.1",
            operating_environment="macOS 14.5 (Apple Silicon M3)",
            preferences=[
                "Prefers concise step-by-step terminal or UI instructions",
                "Works with large 4K video files (500MB - 4GB)",
            ],
            created_at="2026-10-12 09:15",
            avatar_initials="MP",
        ),
        "cust_daniel": Customer(
            id="cust_daniel",
            display_name="Daniel Kim",
            email="dkim@veridianlabs.dev",
            company="Veridian Labs",
            plan="Enterprise Plan",
            product_version="CloudVault CLI v4.1.8 & Web",
            operating_environment="Windows 11 Enterprise (Corporate Proxy)",
            preferences=[
                "Prefers technical root-cause explanations",
                "Uses Okta SAML SSO and EU-West region",
            ],
            created_at="2026-08-03 14:40",
            avatar_initials="DK",
        ),
        "cust_elena": Customer(
            id="cust_elena",
            display_name="Elena Rostova",
            email="elena@meridianarch.com",
            company="Meridian Architecture",
            plan="Business Plan",
            product_version="CloudVault Mobile v3.9.0",
            operating_environment="iOS 18.1 (iPad Pro)",
            preferences=[
                "Needs email confirmation for billing changes",
                "Primary workspace administrator",
            ],
            created_at="2026-09-21 11:05",
            avatar_initials="ER",
        ),
    }

    issues: dict[str, Issue] = {
        "ISS-1042": Issue(
            id="ISS-1042",
            customer_id="cust_maya",
            summary="Large media uploads (>500MB) stall at ~60% on Desktop v4.2.1",
            product_area="Desktop Upload Engine",
            status="Open",
            severity="High",
            created_at="2026-12-16 10:12",
            updated_at="2026-12-16 10:28",
            resolutions=[
                ResolutionStep(
                    id="RES-201",
                    issue_id="ISS-1042",
                    action="Clear CloudVault Desktop local upload cache and restart app",
                    outcome="Failed",
                    confirmed_by="Maya Patel",
                    created_at="2026-12-16 10:19",
                    notes="Upload still stalled at 62% on 1.2GB ProRes file.",
                ),
                ResolutionStep(
                    id="RES-202",
                    issue_id="ISS-1042",
                    action="Disable studio VPN and test upload on direct fiber connection",
                    outcome="Failed",
                    confirmed_by="Maya Patel",
                    created_at="2026-12-16 10:26",
                    notes="Same stall occurred with VPN turned completely off.",
                ),
            ],
        ),
        "ISS-1035": Issue(
            id="ISS-1035",
            customer_id="cust_daniel",
            summary="Okta SAML SSO login fails with Invalid ACS URL error",
            product_area="Authentication & SSO",
            status="Resolved",
            severity="Medium",
            created_at="2026-12-10 15:02",
            updated_at="2026-12-10 15:34",
            resolutions=[
                ResolutionStep(
                    id="RES-190",
                    issue_id="ISS-1035",
                    action="Re-upload IdP XML metadata certificate",
                    outcome="Failed",
                    confirmed_by="Daniel Kim",
                    created_at="2026-12-10 15:14",
                    notes="Certificate was already valid; error persisted.",
                ),
                ResolutionStep(
                    id="RES-191",
                    issue_id="ISS-1035",
                    action="Update Okta ACS callback URL to EU-West tenant endpoint (/sso/eu/acs)",
                    outcome="Worked",
                    confirmed_by="Daniel Kim",
                    created_at="2026-12-10 15:32",
                    notes="All 48 engineers authenticated cleanly after updating callback URL.",
                ),
            ],
        ),
        "ISS-1048": Issue(
            id="ISS-1048",
            customer_id="cust_daniel",
            summary="Asset-published webhook deliveries timing out after 10s",
            product_area="Webhooks & API",
            status="Open",
            severity="Medium",
            created_at="2026-12-17 16:20",
            updated_at="2026-12-17 16:38",
            resolutions=[
                ResolutionStep(
                    id="RES-210",
                    issue_id="ISS-1048",
                    action="Verify webhook signing secret and rotate HMAC key",
                    outcome="Failed",
                    confirmed_by="Daniel Kim",
                    created_at="2026-12-17 16:35",
                    notes="Signatures match; endpoint simply times out before returning 200.",
                ),
            ],
        ),
        "ISS-1051": Issue(
            id="ISS-1051",
            customer_id="cust_elena",
            summary="Duplicate charge on Business-to-Enterprise upgrade & workspace locked",
            product_area="Billing & Workspace Access",
            status="Escalated",
            severity="Critical",
            created_at="2026-12-18 09:05",
            updated_at="2026-12-18 09:22",
            resolutions=[
                ResolutionStep(
                    id="RES-215",
                    issue_id="ISS-1051",
                    action="Sign out and refresh workspace license token on iOS app",
                    outcome="Failed",
                    confirmed_by="Elena Rostova",
                    created_at="2026-12-18 09:12",
                    notes="Workspace remained read-only due to billing lock flag.",
                ),
                ResolutionStep(
                    id="RES-216",
                    issue_id="ISS-1051",
                    action="Verify invoice #CV-9914 status and prepare human billing handoff",
                    outcome="Pending",
                    confirmed_by="AI Support Agent",
                    created_at="2026-12-18 09:21",
                    notes="Requires human billing specialist to void duplicate charge and unlock workspace.",
                ),
            ],
        ),
    }

    memories: dict[str, list[MemoryItem]] = {
        "cust_maya": [
            MemoryItem(
                id="MEM-101",
                customer_id="cust_maya",
                category="Environment",
                content="Runs CloudVault Desktop v4.2.1 on macOS 14.5 (Apple Silicon M3).",
                source="Customer Statement",
                timestamp="2026-12-16 10:14",
                issue_id="ISS-1042",
                relevance_score=0.97,
            ),
            MemoryItem(
                id="MEM-102",
                customer_id="cust_maya",
                category="Issue History",
                content="Uploads larger than 500MB (4K ProRes video) consistently stall around 60%.",
                source="Customer Statement",
                timestamp="2026-12-16 10:14",
                issue_id="ISS-1042",
                relevance_score=0.96,
            ),
            MemoryItem(
                id="MEM-103",
                customer_id="cust_maya",
                category="Failed Fix",
                content="Clearing local Desktop upload cache and restarting did NOT resolve upload stalls.",
                source="Confirmed Outcome",
                timestamp="2026-12-16 10:19",
                issue_id="ISS-1042",
                relevance_score=0.95,
            ),
            MemoryItem(
                id="MEM-104",
                customer_id="cust_maya",
                category="Failed Fix",
                content="Disabling studio VPN on direct fiber connection did NOT resolve upload stalls.",
                source="Confirmed Outcome",
                timestamp="2026-12-16 10:26",
                issue_id="ISS-1042",
                relevance_score=0.94,
            ),
            MemoryItem(
                id="MEM-105",
                customer_id="cust_maya",
                category="Preference",
                content="Prefers concise step-by-step instructions without repeating previously tried steps.",
                source="Customer Statement",
                timestamp="2026-12-16 10:27",
                issue_id=None,
                relevance_score=0.84,
            ),
        ],
        "cust_daniel": [
            MemoryItem(
                id="MEM-201",
                customer_id="cust_daniel",
                category="Environment",
                content="Uses CloudVault CLI v4.1.8 on Windows 11 Enterprise behind corporate proxy (EU-West tenant).",
                source="Customer Statement",
                timestamp="2026-12-10 15:05",
                issue_id="ISS-1035",
                relevance_score=0.95,
            ),
            MemoryItem(
                id="MEM-202",
                customer_id="cust_daniel",
                category="Verified Resolution",
                content="Okta SAML SSO issue (ISS-1035) resolved by pointing ACS URL to EU-West endpoint /sso/eu/acs.",
                source="Confirmed Outcome",
                timestamp="2026-12-10 15:34",
                issue_id="ISS-1035",
                relevance_score=0.88,
            ),
            MemoryItem(
                id="MEM-203",
                customer_id="cust_daniel",
                category="Failed Fix",
                content="Rotating HMAC webhook signing key did NOT fix 10s webhook delivery timeouts.",
                source="Confirmed Outcome",
                timestamp="2026-12-17 16:35",
                issue_id="ISS-1048",
                relevance_score=0.96,
            ),
        ],
        "cust_elena": [
            MemoryItem(
                id="MEM-301",
                customer_id="cust_elena",
                category="Environment",
                content="Primary admin on CloudVault Mobile v3.9.0 (iOS 18.1, iPad Pro), Business Plan upgrading to Enterprise.",
                source="System Data",
                timestamp="2026-12-18 09:06",
                issue_id="ISS-1051",
                relevance_score=0.94,
            ),
            MemoryItem(
                id="MEM-302",
                customer_id="cust_elena",
                category="Constraint",
                content="Workspace locked in read-only mode after duplicate charge on invoice #CV-9914; requires human billing approval.",
                source="System Data",
                timestamp="2026-12-18 09:20",
                issue_id="ISS-1051",
                relevance_score=0.98,
            ),
            MemoryItem(
                id="MEM-303",
                customer_id="cust_elena",
                category="Failed Fix",
                content="Signing out and refreshing iOS license token did NOT clear workspace billing lock.",
                source="Confirmed Outcome",
                timestamp="2026-12-18 09:12",
                issue_id="ISS-1051",
                relevance_score=0.91,
            ),
        ],
    }

    conversations: dict[str, Conversation] = {
        "CONV-001": Conversation(
            id="CONV-001",
            customer_id="cust_maya",
            title="Session 1: Large 4K video upload stalls at 60%",
            status="Closed",
            started_at="2026-12-16 10:12",
            updated_at="2026-12-16 10:28",
            issue_id="ISS-1042",
            messages=[
                Message(
                    id="MSG-101",
                    conversation_id="CONV-001",
                    role="customer",
                    content=(
                        "Hi, I'm trying to upload 1.2GB 4K ProRes video files using CloudVault Desktop "
                        "v4.2.1 on macOS 14.5 (Apple Silicon M3), and every upload over 500MB stalls around 60%."
                    ),
                    created_at="2026-12-16 10:12",
                ),
                Message(
                    id="MSG-102",
                    conversation_id="CONV-001",
                    role="assistant",
                    content=(
                        "Thanks for sharing your setup (CloudVault Desktop v4.2.1 on macOS 14.5 M3). "
                        "Let's start with a safe first check: please clear the local upload cache under "
                        "**Preferences -> Storage -> Clear Upload Cache**, restart the app, and retry one file."
                    ),
                    created_at="2026-12-16 10:14",
                    classification="New Issue",
                    memory_enabled=True,
                    retrieved_memory_ids=[],
                    new_memory_ids=["MEM-101", "MEM-102"],
                ),
                Message(
                    id="MSG-103",
                    conversation_id="CONV-001",
                    role="customer",
                    content=(
                        "Just tried clearing the cache and restarting — still stalled at 62%. "
                        "I also turned off our studio VPN completely on direct fiber and got the exact same stall."
                    ),
                    created_at="2026-12-16 10:26",
                ),
                Message(
                    id="MSG-104",
                    conversation_id="CONV-001",
                    role="assistant",
                    content=(
                        "Got it — I've recorded that **clearing the upload cache** and **disabling the VPN** "
                        "both failed to resolve the stall, so we won't ask you to repeat either step. "
                        "I've kept ticket **ISS-1042** open. When you're back at your desk, message us anytime "
                        "and we'll jump straight to transport-level diagnostics."
                    ),
                    created_at="2026-12-16 10:28",
                    classification="Follow-up",
                    memory_enabled=True,
                    retrieved_memory_ids=["MEM-101", "MEM-102"],
                    new_memory_ids=["MEM-103", "MEM-104", "MEM-105"],
                ),
            ],
        ),
        "CONV-002": Conversation(
            id="CONV-002",
            customer_id="cust_maya",
            title="Session 2: Return contact (Ready for Demo)",
            status="Active",
            started_at="2026-12-18 21:00",
            updated_at="2026-12-18 21:00",
            issue_id="ISS-1042",
            messages=[],
        ),
        "CONV-003": Conversation(
            id="CONV-003",
            customer_id="cust_daniel",
            title="Session 1: Okta SAML SSO callback mismatch",
            status="Closed",
            started_at="2026-12-10 15:02",
            updated_at="2026-12-10 15:34",
            issue_id="ISS-1035",
            messages=[
                Message(
                    id="MSG-201",
                    conversation_id="CONV-003",
                    role="customer",
                    content="Our EU-West engineering team on Windows 11 / CLI v4.1.8 is getting 'Invalid ACS URL' during Okta SAML login.",
                    created_at="2026-12-10 15:02",
                ),
                Message(
                    id="MSG-202",
                    conversation_id="CONV-003",
                    role="assistant",
                    content="Since your tenant is hosted in EU-West, please update your Okta Single Sign-On ACS URL to `https://auth.cloudvault.io/sso/eu/acs` rather than the default US endpoint.",
                    created_at="2026-12-10 15:20",
                    classification="New Issue",
                    memory_enabled=True,
                    retrieved_memory_ids=[],
                    new_memory_ids=["MEM-201"],
                ),
                Message(
                    id="MSG-203",
                    conversation_id="CONV-003",
                    role="customer",
                    content="That fixed it! All 48 engineers can sign in now.",
                    created_at="2026-12-10 15:32",
                ),
                Message(
                    id="MSG-204",
                    conversation_id="CONV-003",
                    role="assistant",
                    content="Awesome — I've marked **ISS-1035** as Resolved and saved the confirmed EU-West ACS fix to your profile history.",
                    created_at="2026-12-10 15:34",
                    classification="Follow-up",
                    memory_enabled=True,
                    retrieved_memory_ids=["MEM-201"],
                    new_memory_ids=["MEM-202"],
                ),
            ],
        ),
        "CONV-004": Conversation(
            id="CONV-004",
            customer_id="cust_daniel",
            title="Session 2: Webhook retry timeouts on EU-West",
            status="Active",
            started_at="2026-12-17 16:20",
            updated_at="2026-12-17 16:38",
            issue_id="ISS-1048",
            messages=[
                Message(
                    id="MSG-205",
                    conversation_id="CONV-004",
                    role="customer",
                    content="Asset-published webhooks are failing with 10s timeouts. I already verified and rotated the HMAC signing key with no change.",
                    created_at="2026-12-17 16:25",
                ),
                Message(
                    id="MSG-206",
                    conversation_id="CONV-004",
                    role="assistant",
                    content=(
                        "Welcome back, Daniel. I see you're on the EU-West Enterprise tenant and already ruled out "
                        "the HMAC signing key (recorded so we won't revisit it). Are your webhook consumers doing "
                        "synchronous processing before returning HTTP 200?"
                    ),
                    created_at="2026-12-17 16:38",
                    classification="New Issue",
                    memory_enabled=True,
                    retrieved_memory_ids=["MEM-201"],
                    new_memory_ids=["MEM-203"],
                ),
            ],
        ),
        "CONV-005": Conversation(
            id="CONV-005",
            customer_id="cust_elena",
            title="Session 1: Duplicate upgrade charge & workspace lock",
            status="Escalated",
            started_at="2026-12-18 09:05",
            updated_at="2026-12-18 09:22",
            issue_id="ISS-1051",
            messages=[
                Message(
                    id="MSG-301",
                    conversation_id="CONV-005",
                    role="customer",
                    content=(
                        "We upgraded from Business to Enterprise this morning on my iPad Pro (iOS 18.1, Mobile v3.9.0), "
                        "got charged twice on invoice #CV-9914, and now our entire workspace is locked in read-only mode!"
                    ),
                    created_at="2026-12-18 09:05",
                ),
                Message(
                    id="MSG-302",
                    conversation_id="CONV-005",
                    role="assistant",
                    content=(
                        "I'm sorry about the disruption, Elena. First, could you sign out and refresh your license "
                        "token in the CloudVault Mobile app to see if it's a local cache lock?"
                    ),
                    created_at="2026-12-18 09:08",
                    classification="New Issue",
                    memory_enabled=True,
                    retrieved_memory_ids=[],
                    new_memory_ids=["MEM-301"],
                ),
                Message(
                    id="MSG-303",
                    conversation_id="CONV-005",
                    role="customer",
                    content="Tried signing out and refreshing — still locked in read-only mode. Please refund the duplicate charge and unlock us immediately.",
                    created_at="2026-12-18 09:12",
                ),
                Message(
                    id="MSG-304",
                    conversation_id="CONV-005",
                    role="assistant",
                    content=(
                        "Because voiding a duplicate charge and overriding a workspace billing lock require human "
                        "billing authorization, I have immediately **escalated ticket ISS-1051** with a complete "
                        "handoff summary so a specialist can resolve this without asking you to repeat any steps."
                    ),
                    created_at="2026-12-18 09:22",
                    classification="Escalation",
                    memory_enabled=True,
                    retrieved_memory_ids=["MEM-301"],
                    new_memory_ids=["MEM-302", "MEM-303"],
                ),
            ],
        ),
    }

    handoffs: dict[str, Handoff] = {
        "HO-501": Handoff(
            id="HO-501",
            issue_id="ISS-1051",
            customer_id="cust_elena",
            reason="Billing refund authorization & production workspace lock override (outside AI agent authority)",
            severity="Critical",
            summary=(
                "Customer (Meridian Architecture, workspace admin) upgraded from Business to Enterprise "
                "and received a duplicate charge on invoice #CV-9914. Their workspace is currently locked "
                "in read-only mode, blocking active team collaboration."
            ),
            customer_context="Elena Rostova · Business -> Enterprise Upgrade · CloudVault Mobile v3.9.0 on iOS 18.1 (iPad Pro)",
            attempted_steps=[
                "Signed out and refreshed iOS license token — Failed (server-side billing lock persists)",
                "Verified invoice reference #CV-9914 and confirmed customer identity — Completed",
            ],
            recommended_next_action=(
                "1) Void duplicate transaction on invoice #CV-9914 in Stripe; "
                "2) Clear read-only billing lock flag on Meridian Architecture tenant; "
                "3) Send confirmation email to elena@meridianarch.com."
            ),
            status="Pending Handoff",
            created_at="2026-12-18 09:22",
        )
    }

    return deepcopy(
        {
            "customers": customers,
            "issues": issues,
            "memories": memories,
            "conversations": conversations,
            "handoffs": handoffs,
            "counters": {
                "msg": 400,
                "mem": 400,
                "conv": 10,
                "iss": 1060,
                "res": 250,
                "ho": 510,
            },
        }
    )


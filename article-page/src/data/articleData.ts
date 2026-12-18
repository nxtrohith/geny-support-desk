export interface SectionMeta {
  id: string;
  number: string;
  shortTitle: string;
  title: string;
}

export const ARTICLE_SECTIONS: SectionMeta[] = [
  { id: "problem", number: "01", shortTitle: "The Problem", title: "Why Conventional Chatbots Forget" },
  { id: "solution", number: "02", shortTitle: "The Approach", title: "Remembering What Matters Next" },
  { id: "workflow", number: "03", shortTitle: "Agent Workflow", title: "Inside a Single Support Turn" },
  { id: "hindsight", number: "04", shortTitle: "Hindsight Lifecycle", title: "The Hindsight Persistent-Memory Loop" },
  { id: "three-interactions", number: "05", shortTitle: "Case Study", title: "Three Interactions, One Customer" },
  { id: "safety", number: "06", shortTitle: "Safety & Handoff", title: "Guardrails, Corrections, and Escalation" },
  { id: "lessons", number: "07", shortTitle: "Engineering Lessons", title: "Design Trade-offs from the Codebase" },
  { id: "whats-next", number: "08", shortTitle: "What's Next", title: "From Prototype to Production Stack" },
];

export interface WorkflowStep {
  step: number;
  activeNode:
    | "customer"
    | "identify"
    | "classify"
    | "hindsight"
    | "reason"
    | "respond"
    | "memory_update"
    | "handoff";
  label: string;
  title: string;
  codeRef: string;
  packetText: string;
  explanation: string;
  statusTag: string;
  retrievedItems?: { category: string; text: string; score: string }[];
  retainedItem?: { category: string; text: string; source: string };
}

export const RECURRING_WORKFLOW_STEPS: WorkflowStep[] = [
  {
    step: 1,
    activeNode: "customer",
    label: "Step 1 · Customer Input",
    title: "Customer sends a recurring failure report",
    codeRef: "src/ui/chat_view.py · _dispatch_message()",
    packetText: '"My file uploads are failing again."',
    explanation:
      "Maya Patel opens a fresh support session (CONV-002) two days after her first contact. Notice her message contains no OS version, app build, or ticket ID.",
    statusTag: "Origin: Customer UI",
  },
  {
    step: 2,
    activeNode: "customer",
    label: "Step 2 · Transport",
    title: "Message enters SupportAgentService",
    codeRef: "src/agent_service.py:281 · send_customer_message()",
    packetText: "customer_id='cust_maya', conv='CONV-002'",
    explanation:
      "The Streamlit UI hands the message over the typed service boundary to SupportAgentService. First, SENSITIVE_PATTERNS checks for leaked credentials or card digits.",
    statusTag: "Packet -> Agent",
  },
  {
    step: 3,
    activeNode: "identify",
    label: "Step 3 · Identification",
    title: "Customer Identification resolves profile & active ticket",
    codeRef: "src/agent_service.py:317 · get_customer()",
    packetText: "Maya Patel · Desktop v4.2.1 · macOS 14.5",
    explanation:
      "Customer identification resolves cust_maya (Northstar Film Co.) and links the new session to her existing open issue ISS-1042 without asking her to re-introduce herself.",
    statusTag: "Implemented (In-Memory)",
  },
  {
    step: 4,
    activeNode: "classify",
    label: "Step 4 · Classification",
    title: "Request Classification detects a Returning Issue",
    codeRef: "src/agent_service.py:413 · _classify_request()",
    packetText: "classification = 'Returning Issue'",
    explanation:
      "Because cust_maya already has an unresolved ticket (ISS-1042), _classify_request() tags this turn as Returning Issue rather than New Issue.",
    statusTag: "Rule-Based Router",
  },
  {
    step: 5,
    activeNode: "hindsight",
    label: "Step 5 · Hindsight Recall",
    title: "Query travels to Hindsight Memory Retrieval",
    codeRef: "src/agent_service.py:454 · _retrieve_relevant_memories()",
    packetText: "Querying active bank (superseded=False, >= 0.72)",
    explanation:
      "A retrieval packet queries Maya's memory bank. Non-superseded facts surface with relevance scores boosted for Environment (+0.25), Failed Fix (+0.22), and matching issue_id (+0.15).",
    statusTag: "Reading Memory Bank",
    retrievedItems: [
      { category: "Issue History", text: "Previous upload failure: >500MB 4K ProRes stalls at ~60% (ISS-1042)", score: "0.96" },
      { category: "Environment", text: "Application version: CloudVault Desktop v4.2.1 on macOS 14.5 (M3)", score: "0.97" },
      { category: "Failed Fix", text: "Attempted: Clearing local upload cache — Failed (RES-201)", score: "0.95" },
      { category: "Failed Fix", text: "Attempted: Disabling studio VPN — Failed (RES-202)", score: "0.94" },
    ],
  },
  {
    step: 6,
    activeNode: "reason",
    label: "Step 6 · Context Return",
    title: "Retrieved memories return to Context-Aware Reasoning",
    codeRef: "src/agent_service.py:350 · retrieved_memories",
    packetText: "4 recalled MemoryItems -> Reasoning Context",
    explanation:
      "Instead of raw chat logs, only compact, high-relevance facts and prior ResolutionStep outcomes flow into the reasoning stage.",
    statusTag: "Context Packet Returned",
    retrievedItems: [
      { category: "Issue History", text: "Previous upload failure: >500MB 4K ProRes stalls at ~60% (ISS-1042)", score: "0.96" },
      { category: "Environment", text: "Application version: CloudVault Desktop v4.2.1 on macOS 14.5 (M3)", score: "0.97" },
      { category: "Failed Fix", text: "Attempted: Clearing local upload cache — Failed (RES-201)", score: "0.95" },
      { category: "Failed Fix", text: "Attempted: Disabling studio VPN — Failed (RES-202)", score: "0.94" },
    ],
  },
  {
    step: 7,
    activeNode: "reason",
    label: "Step 7 · Reasoning",
    title: "Agent rules out failed fixes and selects transport diagnostic",
    codeRef: "src/agent_service.py:716 · _generate_memory_aware_response()",
    packetText: "Skip RES-201 & RES-202 -> Chunked Transfer + HTTP/3 OFF",
    explanation:
      "Inspecting active_issue.resolutions where outcome == 'Failed', the agent skips both cache clearing and VPN disabling, advancing directly to Chunked Transfer Mode (64MB) + HTTP/3 OFF.",
    statusTag: "Failed-Step Avoidance",
  },
  {
    step: 8,
    activeNode: "respond",
    label: "Step 8 · Response",
    title: "Grounded reply travels back to Customer",
    codeRef: "src/models.py:122 · AgentTurnResult",
    packetText: '"Welcome back, Maya — skipping cache & VPN checks..."',
    explanation:
      "The response confirms Maya's Desktop v4.2.1 / macOS 14.5 setup, acknowledges what already failed, and delivers the next actionable step.",
    statusTag: "Response -> Customer",
  },
  {
    step: 9,
    activeNode: "memory_update",
    label: "Step 9 · Memory Update",
    title: "Separate write path retains newly confirmed interaction fact",
    codeRef: "src/agent_service.py:550 · _add_memory()",
    packetText: "is_new=True · Issue History -> Hindsight Store",
    explanation:
      "Independently of the reply, _add_memory() stores a compact Issue History record (or Verified Resolution once confirmed). Prior is_new flags are cleared on the next turn so new writes stay distinguishable.",
    statusTag: "Retained (New Memory)",
    retainedItem: {
      category: "Issue History",
      text: "Returned for persistent >500MB upload stall; moving to Chunked Transfer + HTTP/3 toggle diagnostic.",
      source: "Agent Inference",
    },
  },
];

export const RETRIEVE_CODE_LINES = {
  filename: "src/agent_service.py",
  symbol: "_retrieve_relevant_memories()",
  startLine: 454,
  highlightLines: [458, 468, 470, 472, 482, 487],
  note: "Actual scoring logic in the repository. Note that superseded memories are excluded before scoring, and category boosts allow short follow-up queries to still surface Environment and Failed Fix constraints.",
  code: `def _retrieve_relevant_memories(
    self, customer_id: str, query: str, issue_id: Optional[str]
) -> list[MemoryItem]:
    """Score and retrieve only relevant memories for the active customer."""
    all_active = self.get_customer_memories(customer_id, include_superseded=False)
    query_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))

    scored: list[tuple[float, MemoryItem]] = []
    for mem in all_active:
        mem_tokens = set(re.findall(r"[a-z0-9]+", mem.content.lower()))
        overlap = len(query_tokens & mem_tokens)
        score = 0.55

        # Boost environment, failed fixes, and matching issue memories
        if mem.category == "Environment":
            score += 0.25
        if mem.category in ("Failed Fix", "Constraint"):
            score += 0.22
        if issue_id and mem.issue_id == issue_id:
            score += 0.15
        if mem.category == "Verified Resolution" and any(
            w in query.lower() for w in ("related", "export", "sso", "previous", "before")
        ):
            score += 0.20

        score += min(overlap * 0.06, 0.24)
        score = round(min(score, 0.99), 2)

        if score >= 0.72:
            mem.relevance_score = score
            scored.append((score, mem))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:5]]`,
};

export const ORCHESTRATION_CODE_LINES = {
  filename: "src/agent_service.py",
  symbol: "send_customer_message()",
  startLine: 341,
  highlightLines: [342, 345, 349, 360, 369],
  note: "Every customer turn passes through secret screening, request classification, conditional Hindsight recall (bypassed when memory_enabled=False), and grounded response generation.",
  code: `# Safety / privacy redaction check
has_sensitive = any(pat.search(cleaned) for pat in SENSITIVE_PATTERNS)

# Classify request
classification = self._classify_request(cleaned, customer_id, conv)

# Retrieve relevant memories (only when memory_enabled is True)
retrieved_memories: list[MemoryItem] = []
if memory_enabled:
    retrieved_memories = self._retrieve_relevant_memories(
        customer_id=customer_id, query=cleaned, issue_id=conv.issue_id
    )

active_issue = self.get_ticket(conv.issue_id)
attempted_steps = list(active_issue.resolutions) if active_issue else []
newly_stored: list[MemoryItem] = []
handoff: Optional[Handoff] = self.get_handoff_for_issue(conv.issue_id)

# Generate response & perform state/memory updates
if not memory_enabled:
    reply_text, handoff = self._generate_stateless_response(
        customer=customer,
        conv=conv,
        user_message=cleaned,
        classification=classification,
        has_sensitive=has_sensitive,
    )
else:
    reply_text, newly_stored, active_issue, handoff = (
        self._generate_memory_aware_response(
            customer=customer,
            conv=conv,
            user_message=cleaned,
            classification=classification,
            retrieved_memories=retrieved_memories,
            active_issue=active_issue,
            has_sensitive=has_sensitive,
        )
    )`,
};

export const CORRECT_FACT_CODE_LINES = {
  filename: "src/agent_service.py",
  symbol: "correct_memory_fact()",
  startLine: 141,
  highlightLines: [154, 155, 164, 165],
  note: "Outdated memories are superseded (superseded=True) rather than mutated in place, preserving an audit trail in the UI's 'Superseded / Outdated Facts' expander.",
  code: `def correct_memory_fact(
    self, customer_id: str, memory_id: str, corrected_content: str
) -> MemoryItem:
    """Supersede an inaccurate or stale memory with a customer-corrected fact."""
    cleaned = corrected_content.strip()
    if not cleaned:
        raise AgentServiceError("Corrected memory fact cannot be empty.")

    memories = self._store["memories"].get(customer_id, [])
    target = next((m for m in memories if m.id == memory_id), None)
    if target is None:
        raise AgentServiceError(f"Memory item not found: {memory_id}")

    target.superseded = True
    updated = MemoryItem(
        id=self._next_id("mem", "MEM"),
        customer_id=customer_id,
        category=target.category,
        content=cleaned,
        source="Customer Statement",
        timestamp=self._now_str(),
        issue_id=target.issue_id,
        relevance_score=0.99,
        superseded=False,
        is_new=True,
    )
    memories.append(updated)
    return updated`,
};

export interface JourneyStage {
  id: number;
  label: string;
  session: string;
  sourceLabel: string;
  ticket: string;
  ticketStatus: "Open" | "Resolved" | "Escalated";
  customerTimestamp: string;
  agentTimestamp: string;
  customerMessage: string;
  agentReply: string;
  recalledMemories: { id: string; category: string; text: string; score: string }[];
  storedMemories: { id: string; category: string; text: string }[];
  steps: { id: string; action: string; outcome: "Failed" | "Worked" | "Pending" }[];
}

export const MAYA_JOURNEY: JourneyStage[] = [
  {
    id: 1,
    label: "Interaction 1 — First Contact",
    session: "CONV-001 · Initial Support Session",
    sourceLabel: "Seeded transcript from src/mock_data.py (MSG-101 to MSG-104)",
    ticket: "ISS-1042",
    ticketStatus: "Open",
    customerTimestamp: "2026-12-16 10:26",
    agentTimestamp: "2026-12-16 10:28",
    customerMessage:
      "Hi, I'm trying to upload 1.2GB 4K ProRes video files using CloudVault Desktop v4.2.1 on macOS 14.5 (Apple Silicon M3), and every upload over 500MB stalls around 60%. Just tried clearing the cache and restarting — still stalled at 62%. I also turned off our studio VPN completely on direct fiber and got the exact same stall.",
    agentReply:
      "Got it — I've recorded that clearing the upload cache and disabling the VPN both failed to resolve the stall, so we won't ask you to repeat either step. I've kept ticket ISS-1042 open. When you're back at your desk, message us anytime and we'll jump straight to transport-level diagnostics.",
    recalledMemories: [
      { id: "MEM-101", category: "Environment", text: "Runs CloudVault Desktop v4.2.1 on macOS 14.5 (Apple Silicon M3).", score: "0.97" },
      { id: "MEM-102", category: "Issue History", text: "Uploads larger than 500MB (4K ProRes video) consistently stall around 60%.", score: "0.96" },
    ],
    storedMemories: [
      { id: "MEM-103", category: "Failed Fix", text: "Clearing local Desktop upload cache and restarting did NOT resolve upload stalls." },
      { id: "MEM-104", category: "Failed Fix", text: "Disabling studio VPN on direct fiber connection did NOT resolve upload stalls." },
      { id: "MEM-105", category: "Preference", text: "Prefers concise step-by-step instructions without repeating previously tried steps." },
    ],
    steps: [
      { id: "RES-201", action: "Clear CloudVault Desktop local upload cache and restart app", outcome: "Failed" },
      { id: "RES-202", action: "Disable studio VPN and test upload on direct fiber connection", outcome: "Failed" },
    ],
  },
  {
    id: 2,
    label: "Interaction 2 — Customer Returns",
    session: "CONV-002 · New Session Two Days Later",
    sourceLabel: "Verified demo prompt & test case (DEMO_PROMPTS['cust_maya'] + test_agent_service.py)",
    ticket: "ISS-1042",
    ticketStatus: "Resolved",
    customerTimestamp: "2026-12-18 21:01",
    agentTimestamp: "2026-12-18 21:01",
    customerMessage:
      "Hi again, my large video uploads are still stalling around 60% and failing. What should I try next?",
    agentReply:
      "Welcome back, Maya. I remember you're on CloudVault Desktop v4.2.1 (macOS 14.5 (Apple Silicon M3)) and that we already ruled out Clear CloudVault Desktop local upload cache and restart app and Disable studio VPN and test upload on direct fiber connection — so we'll skip both. Open Preferences -> Network -> Advanced, toggle Chunked Transfer Mode (64MB) ON and turn Use HTTP/3 (QUIC) OFF.",
    recalledMemories: [
      { id: "MEM-101", category: "Environment", text: "Runs CloudVault Desktop v4.2.1 on macOS 14.5 (Apple Silicon M3).", score: "0.97" },
      { id: "MEM-103", category: "Failed Fix", text: "Clearing local Desktop upload cache and restarting did NOT resolve upload stalls.", score: "0.95" },
      { id: "MEM-104", category: "Failed Fix", text: "Disabling studio VPN on direct fiber connection did NOT resolve upload stalls.", score: "0.94" },
    ],
    storedMemories: [
      { id: "MEM-401", category: "Issue History", text: "Returned for persistent >500MB upload stall; moving to Chunked Transfer + HTTP/3 toggle diagnostic." },
      { id: "MEM-402", category: "Verified Resolution", text: "Confirmed fix for ISS-1042: Enabled Chunked Transfer Mode and disabled HTTP/3 transport resolved the issue." },
    ],
    steps: [
      { id: "RES-201", action: "Clear CloudVault Desktop local upload cache and restart app", outcome: "Failed" },
      { id: "RES-202", action: "Disable studio VPN and test upload on direct fiber connection", outcome: "Failed" },
      { id: "RES-251", action: "Enable Chunked Transfer Mode (64MB) and disable HTTP/3 in Desktop v4.2.1", outcome: "Worked" },
    ],
  },
  {
    id: 3,
    label: "Interaction 3 — Related Issue",
    session: "Follow-up Session · Linked New Ticket",
    sourceLabel: "Demo prompt #3 in src/mock_data.py (SupportAgentService branch 5)",
    ticket: "ISS-1061",
    ticketStatus: "Open",
    customerTimestamp: "2026-12-18 21:06",
    agentTimestamp: "2026-12-18 21:06",
    customerMessage:
      "Now that uploads work, my batch export to shared folders is hanging on the same Mac. Could it be related?",
    agentReply:
      "Good catch checking if these are connected, Maya. I opened ISS-1061 — since disabling HTTP/3 + enabling Chunked Transfer resolved your large upload stall on ISS-1042, let's verify whether the same conditions apply here: check if batch exports are >500MB 4K files and set Max Parallel Exports to 2 under Preferences -> Export.",
    recalledMemories: [
      { id: "MEM-101", category: "Environment", text: "Runs CloudVault Desktop v4.2.1 on macOS 14.5 (Apple Silicon M3).", score: "0.95" },
      { id: "MEM-402", category: "Verified Resolution", text: "Confirmed fix for ISS-1042: Enabled Chunked Transfer Mode and disabled HTTP/3 transport resolved the issue.", score: "0.92" },
    ],
    storedMemories: [
      { id: "MEM-403", category: "Issue History", text: "Reported related batch export hang to shared folders (ISS-1061) on macOS 14.5." },
    ],
    steps: [
      { id: "RES-252", action: "Verify concurrent export worker limit (set max parallel exports to 2)", outcome: "Pending" },
    ],
  },
];

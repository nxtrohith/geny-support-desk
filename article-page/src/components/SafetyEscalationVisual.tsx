import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

const GUARDRAILS = [
  {
    id: "secrets",
    tab: "1. Secret Filtering",
    pill: "SENSITIVE_PATTERNS",
    pillClass: "pill-red",
    trigger: '"Here is my api_key=sk-secret-123456789 to check my account."',
    action:
      "Regex screening in src/agent_service.py:37 detects payment card sequences and password/api_key/secret_token assignments. Memory writes are aborted (newly_stored_memories == []).",
    outcome:
      "Blocked storing sensitive credentials/payment details in Hindsight memory and prompted the customer to share non-sensitive error codes instead.",
  },
  {
    id: "supersede",
    tab: "2. Fact Superseding",
    pill: "superseded=True",
    pillClass: "pill-navy",
    trigger: '"Quick update — we upgraded our Windows 11 build agents from CLI v4.1.8 to v4.2.3."',
    action:
      "Either automatic upgrade detection or the UI's correct_memory_fact() marks the old Environment item target.superseded = True before appending the updated fact.",
    outcome:
      "Stale records remain visible in the UI's 'Superseded / Outdated Facts' expander for auditability, while active retrieval filters them out.",
  },
  {
    id: "handoff",
    tab: "3. Human Escalation",
    pill: "escalate_conversation()",
    pillClass: "pill-amber",
    trigger: '"Because of these outages I missed a client deadline. Can you issue a 50% refund?"',
    action:
      "_classify_request() returns 'Escalation'. escalate_conversation() updates the ticket to Escalated and bundles customer_context plus attempted_steps into a Handoff (HO-*) record.",
    outcome:
      "Human specialists receive a structured Markdown-exportable brief (Download Brief (.md)) and confirm high-impact actions without making the customer repeat context.",
  },
];

export function SafetyEscalationVisual() {
  const [activeId, setActiveId] = useState("handoff");
  const current = GUARDRAILS.find((g) => g.id === activeId) ?? GUARDRAILS[2];

  return (
    <figure className="diagram-figure">
      <div className="diagram-header">
        <span className="diagram-title">Figure 5 · Safety Guardrails, Corrections, and Human Handoff</span>
        <div className="seg-group" role="tablist" aria-label="Guardrail workflows">
          {GUARDRAILS.map((g) => (
            <button
              key={g.id}
              type="button"
              role="tab"
              aria-selected={activeId === g.id}
              className={`ctrl-btn ${activeId === g.id ? "primary" : ""}`}
              onClick={() => setActiveId(g.id)}
            >
              {g.tab}
            </button>
          ))}
        </div>
      </div>

      <div className="diagram-body">
        <AnimatePresence mode="wait">
          <motion.div
            key={current.id}
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.18 }}
            style={{ display: "grid", gap: "0.75rem" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
              <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.75rem", color: "#666666" }}>
                Trigger: {current.trigger}
              </span>
              <span className={`pill ${current.pillClass}`}>{current.pill}</span>
            </div>

            <div className="split-comparison" style={{ margin: 0 }}>
              <div className="split-col" style={{ background: "#FAFAF8" }}>
                <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.69rem", fontWeight: 600, color: "#203B63", marginBottom: "0.3rem" }}>
                  INTERNAL MECHANISM
                </div>
                <div style={{ fontSize: "0.86rem", color: "#2E2E2E" }}>{current.action}</div>
              </div>
              <div className="split-col" style={{ background: "#FAFAF8" }}>
                <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.69rem", fontWeight: 600, color: "#318C82", marginBottom: "0.3rem" }}>
                  OBSERVABLE OUTCOME
                </div>
                <div style={{ fontSize: "0.86rem", color: "#2E2E2E" }}>{current.outcome}</div>
              </div>
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
    </figure>
  );
}

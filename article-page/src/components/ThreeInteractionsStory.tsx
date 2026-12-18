import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Check, Clock, X } from "lucide-react";
import { MAYA_JOURNEY } from "../data/articleData";

export function ThreeInteractionsStory() {
  const [stageIdx, setStageIdx] = useState(1);
  const [compareMode, setCompareMode] = useState<"without" | "with">("with");
  const stage = MAYA_JOURNEY[stageIdx];

  return (
    <div style={{ display: "grid", gap: "1.75rem", margin: "1.75rem 0" }}>
      {/* Part A: Realistic Support Console Case Study */}
      <figure className="diagram-figure" style={{ margin: 0 }}>
        <div className="diagram-header">
          <span className="diagram-title">
            Case Study · Maya Patel (cust_maya · Northstar Film Co.)
          </span>
          <span className="pill pill-navy">CloudVault Desktop v4.2.1 · macOS 14.5</span>
        </div>

        <div className="diagram-body">
          {/* Timeline Selector */}
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(195px, 1fr))",
              gap: "0.55rem",
              marginBottom: "1.1rem",
            }}
          >
            {MAYA_JOURNEY.map((item, idx) => {
              const active = idx === stageIdx;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setStageIdx(idx)}
                  style={{
                    textAlign: "left",
                    cursor: "pointer",
                    padding: "0.7rem 0.85rem",
                    borderRadius: "4px",
                    background: active ? "#EEF3F9" : "#FAFAF8",
                    border: active ? "1.5px solid #203B63" : "1px solid #E5E5E5",
                    color: "#171717",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      fontFamily: "var(--font-mono)",
                      fontSize: "0.69rem",
                      color: active ? "#203B63" : "#666666",
                      marginBottom: "0.2rem",
                    }}
                  >
                    <span>STAGE 0{item.id}</span>
                    <span>{item.ticket}</span>
                  </div>
                  <div style={{ fontSize: "0.84rem", fontWeight: 600 }}>{item.label}</div>
                </button>
              );
            })}
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={stage.id}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.2 }}
            >
              {/* Session Header */}
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: "0.5rem",
                  paddingBottom: "0.65rem",
                  marginBottom: "0.85rem",
                  borderBottom: "1px solid #E5E5E5",
                }}
              >
                <div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.76rem", color: "#171717", fontWeight: 600 }}>
                    {stage.session}
                  </div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", color: "#666666" }}>
                    {stage.sourceLabel}
                  </div>
                </div>
                <span className={`pill ${stage.ticketStatus === "Resolved" ? "pill-teal" : "pill-navy"}`}>
                  {stage.ticket} · {stage.ticketStatus}
                </span>
              </div>

              {/* Realistic Support Chat Timeline */}
              <div style={{ display: "grid", gap: "0.75rem", marginBottom: "1rem" }}>
                <div
                  style={{
                    padding: "0.85rem 1rem",
                    borderRadius: "4px",
                    background: "#FAFAF8",
                    border: "1px solid #E5E5E5",
                    fontSize: "0.9rem",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "var(--font-mono)", fontSize: "0.7rem", color: "#666666", marginBottom: "0.3rem" }}>
                    <span>MAYA PATEL · CUSTOMER</span>
                    <span>{stage.customerTimestamp}</span>
                  </div>
                  {stage.customerMessage}
                </div>

                {/* Inline Memory Retrieval Annotation */}
                <div
                  style={{
                    padding: "0.55rem 0.85rem",
                    background: "#EEF3F9",
                    borderLeft: "3px solid #203B63",
                    borderRadius: "3px",
                    fontFamily: "var(--font-mono)",
                    fontSize: "0.74rem",
                    color: "#203B63",
                  }}
                >
                  Hindsight Recall: retrieved {stage.recalledMemories.length} active memory items before drafting reply.
                </div>

                <div
                  style={{
                    padding: "0.85rem 1rem",
                    borderRadius: "4px",
                    background: "#FFFFFF",
                    border: "1px solid #D4D4D0",
                    borderLeft: "3px solid #318C82",
                    fontSize: "0.9rem",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "var(--font-mono)", fontSize: "0.7rem", color: "#318C82", marginBottom: "0.3rem" }}>
                    <span>GENY SUPPORT AGENT · MEMORY ON</span>
                    <span>{stage.agentTimestamp}</span>
                  </div>
                  {stage.agentReply}
                </div>
              </div>

              {/* Memory Annotations + Step Ledger */}
              <div className="split-comparison" style={{ margin: 0 }}>
                <div className="split-col" style={{ background: "#FAFAF8" }}>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", fontWeight: 600, color: "#203B63", marginBottom: "0.55rem" }}>
                    MEMORY ANNOTATIONS (RETRIEVED vs. NEW)
                  </div>
                  <div style={{ display: "grid", gap: "0.45rem" }}>
                    {stage.recalledMemories.map((m) => (
                      <div key={m.id} style={{ fontSize: "0.8rem", borderLeft: "2px solid #203B63", paddingLeft: "0.55rem" }}>
                        <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.69rem", color: "#203B63", fontWeight: 600 }}>
                          [RECALLED · {m.category} · {m.score}]{" "}
                        </span>
                        {m.text}
                      </div>
                    ))}
                    {stage.storedMemories.map((m) => (
                      <div key={m.id} style={{ fontSize: "0.8rem", borderLeft: "2px solid #318C82", paddingLeft: "0.55rem" }}>
                        <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.69rem", color: "#318C82", fontWeight: 600 }}>
                          [NEWLY STORED · {m.category}]{" "}
                        </span>
                        {m.text}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="split-col" style={{ background: "#FAFAF8" }}>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", fontWeight: 600, color: "#666666", marginBottom: "0.55rem" }}>
                    RESOLUTION STEP LEDGER ({stage.ticket})
                  </div>
                  <div style={{ display: "grid", gap: "0.5rem" }}>
                    {stage.steps.map((s) => (
                      <div key={s.id} style={{ display: "flex", alignItems: "flex-start", gap: "0.45rem", fontSize: "0.81rem" }}>
                        {s.outcome === "Failed" ? (
                          <X size={14} color="#A63434" style={{ marginTop: "3px", flexShrink: 0 }} />
                        ) : s.outcome === "Worked" ? (
                          <Check size={14} color="#318C82" style={{ marginTop: "3px", flexShrink: 0 }} />
                        ) : (
                          <Clock size={14} color="#9A5B13" style={{ marginTop: "3px", flexShrink: 0 }} />
                        )}
                        <div>
                          <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", color: "#666666" }}>
                            {s.id} ({s.outcome}):{" "}
                          </span>
                          <span style={{ color: "#171717" }}>{s.action}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </motion.div>
          </AnimatePresence>
        </div>
      </figure>

      {/* Part B: Side-by-Side / Interactive Without Memory vs. With Hindsight */}
      <figure className="diagram-figure" style={{ margin: 0 }}>
        <div className="diagram-header">
          <span className="diagram-title">
            Figure 4 · Direct Comparison on Interaction 2 (Memory OFF vs. Memory ON)
          </span>
          <div className="seg-group" role="tablist" aria-label="Comparison mode">
            <button
              type="button"
              role="tab"
              aria-selected={compareMode === "without"}
              className={`ctrl-btn ${compareMode === "without" ? "active-red" : ""}`}
              onClick={() => setCompareMode("without")}
            >
              Without Memory
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={compareMode === "with"}
              className={`ctrl-btn ${compareMode === "with" ? "active-teal" : ""}`}
              onClick={() => setCompareMode("with")}
            >
              With Hindsight
            </button>
          </div>
        </div>

        <div className="diagram-body">
          <AnimatePresence mode="wait">
            {compareMode === "without" ? (
              <motion.div
                key="without"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.18 }}
                style={{
                  padding: "1rem 1.15rem",
                  borderRadius: "4px",
                  background: "#FBF0F0",
                  border: "1px solid rgba(166, 52, 52, 0.25)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span className="pill pill-red">Without Memory · 0 recalled</span>
                  <code className="inline-code">_generate_stateless_response()</code>
                </div>
                <p style={{ margin: "0 0 0.6rem", fontSize: "0.92rem", color: "#171717" }}>
                  &ldquo;I&apos;m sorry to hear your uploads are stalling! To help troubleshoot, could you let me know:
                  1. Which version of CloudVault and operating system you are using?
                  2. Have you tried <strong>clearing your local upload cache</strong> and restarting the app?
                  3. Are you connected to a VPN? Try <strong>disabling your VPN</strong> and retrying the upload.&rdquo;
                </p>
                <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.75rem", color: "#A63434" }}>
                  Result: Starts without historical context and recommends two previously failed fixes.
                </div>
              </motion.div>
            ) : (
              <motion.div
                key="with"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.18 }}
                style={{
                  padding: "1rem 1.15rem",
                  borderRadius: "4px",
                  background: "#EDF6F5",
                  border: "1px solid rgba(49, 140, 130, 0.3)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span className="pill pill-teal">With Hindsight · 4 recalled</span>
                  <code className="inline-code">_generate_memory_aware_response()</code>
                </div>
                <p style={{ margin: "0 0 0.6rem", fontSize: "0.92rem", color: "#171717" }}>
                  &ldquo;Welcome back, Maya. I remember you&apos;re on <strong>CloudVault Desktop v4.2.1</strong> (macOS 14.5 Apple Silicon M3) and that we already ruled out clearing local upload cache and disabling studio VPN — so we&apos;ll skip both.
                  1. Open <strong>Preferences -&gt; Network -&gt; Advanced</strong>.
                  2. Toggle <strong>Chunked Transfer Mode (64MB) ON</strong> and turn <strong>Use HTTP/3 (QUIC) OFF</strong>.&rdquo;
                </p>
                <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.75rem", color: "#318C82" }}>
                  Result: Retrieves relevant history, skips failed fixes, and advances directly to transport resolution.
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <figcaption className="diagram-caption">
          Both outputs above are verified directly in{" "}
          <code className="inline-code">tests/test_agent_service.py</code> (
          <code className="inline-code">test_cross_session_recall_and_failed_step_avoidance</code> and{" "}
          <code className="inline-code">test_stateless_mode_contrast_no_memory_retrieved_or_stored</code>).
        </figcaption>
      </figure>
    </div>
  );
}

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useInView } from "framer-motion";
import { Pause, Play, RotateCcw, SkipBack } from "lucide-react";
import { RECURRING_WORKFLOW_STEPS } from "../data/articleData";

const PACKET_PATHS: Record<number, { from: [number, number]; to: [number, number]; color: string; label: string }> = {
  2: { from: [92, 118], to: [215, 118], color: "#203B63", label: "Incoming message" },
  5: { from: [425, 152], to: [425, 250], color: "#203B63", label: "Recall query" },
  6: { from: [472, 250], to: [610, 152], color: "#318C82", label: "Retrieved context" },
  8: { from: [740, 84], to: [92, 84], color: "#318C82", label: "Grounded reply" },
  9: { from: [825, 152], to: [665, 250], color: "#318C82", label: "Retain new fact" },
};

export function AgentWorkflowAnimation() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const enteredViewport = useInView(containerRef, { once: true, amount: 0.3 });

  const [stepIndex, setStepIndex] = useState<number>(0); // 0..8 -> Steps 1..9
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [hasAutoStarted, setHasAutoStarted] = useState<boolean>(false);
  const [showEscalation, setShowEscalation] = useState<boolean>(false);

  // Auto-start once when the diagram enters the viewport
  useEffect(() => {
    if (enteredViewport && !hasAutoStarted) {
      setHasAutoStarted(true);
      setIsPlaying(true);
    }
  }, [enteredViewport, hasAutoStarted]);

  // Step timer
  useEffect(() => {
    if (!isPlaying || showEscalation) return;
    const timer = setInterval(() => {
      setStepIndex((prev) => {
        if (prev >= RECURRING_WORKFLOW_STEPS.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 2400);
    return () => clearInterval(timer);
  }, [isPlaying, showEscalation]);

  const current = RECURRING_WORKFLOW_STEPS[stepIndex];
  const stepNum = current.step;
  const activePacket = !showEscalation ? PACKET_PATHS[stepNum] : undefined;

  const handlePlayPause = () => {
    setShowEscalation(false);
    if (!isPlaying && stepIndex === RECURRING_WORKFLOW_STEPS.length - 1) {
      setStepIndex(0);
    }
    setIsPlaying((p) => !p);
  };

  const handleReplay = () => {
    setShowEscalation(false);
    setStepIndex(0);
    setIsPlaying(true);
  };

  const handleReset = () => {
    setShowEscalation(false);
    setIsPlaying(false);
    setStepIndex(0);
  };

  const nodeStyle = (nodeId: string) => {
    const active = showEscalation
      ? nodeId === "classify" || nodeId === "handoff"
      : current.activeNode === nodeId;
    const isHandoff = nodeId === "handoff";
    const isMemory = nodeId === "hindsight" || nodeId === "memory_update";
    return {
      fill: active
        ? isHandoff
          ? "#FBF5EB"
          : isMemory
            ? "#EDF6F5"
            : "#EEF3F9"
        : "#FFFFFF",
      stroke: active
        ? isHandoff
          ? "#9A5B13"
          : isMemory
            ? "#318C82"
            : "#203B63"
        : "#D4D4D0",
      strokeWidth: active ? 2 : 1.2,
    };
  };

  return (
    <figure ref={containerRef} className="diagram-figure" aria-label="Animated agent message-processing workflow">
      <div className="diagram-header">
        <div>
          <span className="diagram-title">
            Figure 2 · SupportAgentService Request Pipeline (9-Step Execution Trace)
          </span>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.4rem" }}>
          <button
            type="button"
            className="ctrl-btn primary"
            onClick={handlePlayPause}
            aria-label={isPlaying ? "Pause workflow animation" : "Start workflow animation"}
          >
            {isPlaying ? <Pause size={12} /> : <Play size={12} />}
            <span>{isPlaying ? "Pause" : stepNum === 9 ? "Play" : "Start"}</span>
          </button>

          <button type="button" className="ctrl-btn" onClick={handleReplay} aria-label="Replay animation from Step 1">
            <RotateCcw size={12} />
            <span>Replay</span>
          </button>

          <button type="button" className="ctrl-btn" onClick={handleReset} aria-label="Reset animation to Step 1">
            <SkipBack size={12} />
            <span>Reset</span>
          </button>

          <button
            type="button"
            className={`ctrl-btn ${showEscalation ? "active-red" : ""}`}
            onClick={() => {
              setIsPlaying(false);
              setShowEscalation((v) => !v);
            }}
          >
            <span>{showEscalation ? "Viewing Human Handoff" : "Preview Human Handoff"}</span>
          </button>
        </div>
      </div>

      <div className="diagram-body">
        {/* Step Indicator Strip */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "0.5rem",
            marginBottom: "0.9rem",
          }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.28rem" }} role="tablist" aria-label="Workflow steps">
            {RECURRING_WORKFLOW_STEPS.map((s, idx) => {
              const active = !showEscalation && idx === stepIndex;
              return (
                <button
                  key={s.step}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => {
                    setShowEscalation(false);
                    setIsPlaying(false);
                    setStepIndex(idx);
                  }}
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "0.71rem",
                    padding: "0.22rem 0.52rem",
                    borderRadius: "4px",
                    border: active ? "1px solid #203B63" : "1px solid #E5E5E5",
                    background: active ? "#203B63" : "#FAFAF8",
                    color: active ? "#FFFFFF" : "#666666",
                    cursor: "pointer",
                    fontWeight: active ? 600 : 500,
                  }}
                >
                  {s.step}
                </button>
              );
            })}
          </div>

          <span className="pill pill-muted">
            {showEscalation
              ? "Branch: escalate_conversation()"
              : `Step ${stepNum} of 9 · ${current.statusTag}`}
          </span>
        </div>

        {/* Interactive SVG System Canvas */}
        <div style={{ overflowX: "auto" }}>
          <svg
            viewBox="0 0 920 350"
            style={{ width: "100%", minWidth: "680px", height: "auto", display: "block" }}
            role="img"
            aria-label="Customer support agent architecture flow"
          >
            <defs>
              <marker id="arr-navy" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M0,1 L10,5 L0,9 z" fill="#203B63" />
              </marker>
              <marker id="arr-teal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M0,1 L10,5 L0,9 z" fill="#318C82" />
              </marker>
              <marker id="arr-amber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M0,1 L10,5 L0,9 z" fill="#9A5B13" />
              </marker>
              <marker id="arr-gray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M0,1 L10,5 L0,9 z" fill="#B5B5B0" />
              </marker>
            </defs>

            {/* Background guide rails */}
            <rect x="180" y="34" width="722" height="176" rx="8" fill="#FAFAF8" stroke="#E5E5E5" strokeDasharray="4 4" />
            <text x="196" y="54" fontFamily="JetBrains Mono, monospace" fontSize="10" fontWeight="600" fill="#666666">
              PYTHON ORCHESTRATION · SupportAgentService.send_customer_message()
            </text>

            {/* Static & Animated Connection Paths */}
            {/* Customer -> Identify */}
            <line x1="146" y1="118" x2="196" y2="118" stroke={stepNum === 2 ? "#203B63" : "#CFCFC9"} strokeWidth={stepNum === 2 ? 2 : 1.4} markerEnd={stepNum === 2 ? "url(#arr-navy)" : "url(#arr-gray)"} />
            {/* Identify -> Classify */}
            <line x1="336" y1="118" x2="358" y2="118" stroke={stepNum === 4 ? "#203B63" : "#CFCFC9"} strokeWidth={stepNum === 4 ? 2 : 1.4} markerEnd={stepNum === 4 ? "url(#arr-navy)" : "url(#arr-gray)"} />
            {/* Classify -> Reason */}
            <line x1="498" y1="118" x2="538" y2="118" stroke={stepNum === 7 ? "#203B63" : "#CFCFC9"} strokeWidth={stepNum === 7 ? 2 : 1.4} markerEnd={stepNum === 7 ? "url(#arr-navy)" : "url(#arr-gray)"} />
            {/* Reason -> Response */}
            <line x1="688" y1="118" x2="722" y2="118" stroke={stepNum === 8 ? "#203B63" : "#CFCFC9"} strokeWidth={stepNum === 8 ? 2 : 1.4} markerEnd={stepNum === 8 ? "url(#arr-navy)" : "url(#arr-gray)"} />

            {/* Classify -> Hindsight Recall */}
            <line x1="425" y1="154" x2="425" y2="236" stroke={stepNum === 5 ? "#203B63" : "#CFCFC9"} strokeWidth={stepNum === 5 ? 2 : 1.4} markerEnd={stepNum === 5 ? "url(#arr-navy)" : "url(#arr-gray)"} />
            {/* Hindsight Recall -> Reason */}
            <path d="M472,238 L472,196 L610,196 L610,156" fill="none" stroke={stepNum === 6 ? "#318C82" : "#CFCFC9"} strokeWidth={stepNum === 6 ? 2 : 1.4} markerEnd={stepNum === 6 ? "url(#arr-teal)" : "url(#arr-gray)"} />
            {/* Response -> Memory Update */}
            <path d="M808,154 L808,274 L734,274" fill="none" stroke={stepNum === 9 ? "#318C82" : "#CFCFC9"} strokeWidth={stepNum === 9 ? 2 : 1.4} markerEnd={stepNum === 9 ? "url(#arr-teal)" : "url(#arr-gray)"} />
            {/* Response -> Customer (Top Return Arc) */}
            <path d="M780,84 L780,22 L84,22 L84,82" fill="none" stroke={stepNum === 8 ? "#318C82" : "#D4D4D0"} strokeWidth={stepNum === 8 ? 2 : 1.3} strokeDasharray="5 4" markerEnd={stepNum === 8 ? "url(#arr-teal)" : "url(#arr-gray)"} />
            <text x="415" y="16" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill={stepNum === 8 ? "#318C82" : "#888888"} textAnchor="middle">
              RESPONSE RETURN PATH (AgentTurnResult)
            </text>

            {/* Classify -> Human Handoff (Escalation Branch) */}
            <path d="M385,154 L385,274 L276,274" fill="none" stroke={showEscalation ? "#9A5B13" : "#D4D4D0"} strokeWidth={showEscalation ? 2.2 : 1.3} strokeDasharray="4 4" markerEnd={showEscalation ? "url(#arr-amber)" : "url(#arr-gray)"} />

            {/* NODE 1: CUSTOMER MESSAGE */}
            <g>
              <rect x="18" y="84" width="128" height="68" rx="6" {...nodeStyle("customer")} />
              <text x="30" y="105" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#203B63">
                01 · CUSTOMER
              </text>
              <text x="30" y="123" fontFamily="Inter, sans-serif" fontSize="11.5" fontWeight="600" fill="#171717">
                Customer Msg
              </text>
              <text x="30" y="140" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                CONV-002 input
              </text>
            </g>

            {/* NODE 2: CUSTOMER IDENTIFICATION */}
            <g>
              <rect x="198" y="84" width="138" height="68" rx="6" {...nodeStyle("identify")} />
              <text x="210" y="105" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#203B63">
                02 · IDENTIFY
              </text>
              <text x="210" y="123" fontFamily="Inter, sans-serif" fontSize="11.5" fontWeight="600" fill="#171717">
                Customer ID
              </text>
              <text x="210" y="140" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                cust_maya · ISS-1042
              </text>
            </g>

            {/* NODE 3: REQUEST CLASSIFICATION */}
            <g>
              <rect x="360" y="84" width="138" height="68" rx="6" {...nodeStyle("classify")} />
              <text x="372" y="105" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#203B63">
                03 · CLASSIFY
              </text>
              <text x="372" y="123" fontFamily="Inter, sans-serif" fontSize="11.5" fontWeight="600" fill="#171717">
                Classification
              </text>
              <text x="372" y="140" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                {showEscalation ? "Escalation" : "Returning Issue"}
              </text>
            </g>

            {/* NODE 5: CONTEXT-AWARE REASONING */}
            <g>
              <rect x="540" y="84" width="148" height="68" rx="6" {...nodeStyle("reason")} />
              <text x="552" y="105" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#203B63">
                05 · REASONING
              </text>
              <text x="552" y="123" fontFamily="Inter, sans-serif" fontSize="11.5" fontWeight="600" fill="#171717">
                Context Reasoning
              </text>
              <text x="552" y="140" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                Skip Failed steps
              </text>
            </g>

            {/* NODE 6: RESPONSE GENERATION */}
            <g>
              <rect x="724" y="84" width="156" height="68" rx="6" {...nodeStyle("respond")} />
              <text x="736" y="105" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#203B63">
                06 · RESPOND
              </text>
              <text x="736" y="123" fontFamily="Inter, sans-serif" fontSize="11.5" fontWeight="600" fill="#171717">
                Response Gen
              </text>
              <text x="736" y="140" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                Grounded reply
              </text>
            </g>

            {/* NODE 4: HINDSIGHT MEMORY RETRIEVAL */}
            <g>
              <rect x="334" y="238" width="212" height="74" rx="6" {...nodeStyle("hindsight")} />
              <text x="348" y="260" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#318C82">
                04 · HINDSIGHT RETRIEVAL
              </text>
              <text x="348" y="279" fontFamily="Inter, sans-serif" fontSize="12" fontWeight="600" fill="#171717">
                Memory Recall (&gt;= 0.72)
              </text>
              <text x="348" y="297" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                Environment · Failed Fix · Issue
              </text>
            </g>

            {/* NODE 7: MEMORY UPDATE */}
            <g>
              <rect x="574" y="238" width="158" height="74" rx="6" {...nodeStyle("memory_update")} />
              <text x="588" y="260" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#318C82">
                07 · MEMORY UPDATE
              </text>
              <text x="588" y="279" fontFamily="Inter, sans-serif" fontSize="12" fontWeight="600" fill="#171717">
                Retain New Fact
              </text>
              <text x="588" y="297" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                _add_memory(is_new=True)
              </text>
            </g>

            {/* BRANCH NODE: HUMAN HANDOFF */}
            <g>
              <rect x="54" y="238" width="220" height="74" rx="6" {...nodeStyle("handoff")} />
              <text x="68" y="260" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fontWeight="600" fill="#9A5B13">
                ESCALATION BRANCH
              </text>
              <text x="68" y="279" fontFamily="Inter, sans-serif" fontSize="12" fontWeight="600" fill="#171717">
                Human Handoff (HO-*)
              </text>
              <text x="68" y="297" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#666666">
                Refunds / account locks -&gt; Queue
              </text>
            </g>

            {/* Moving Data Packet Indicator */}
            {activePacket && (
              <motion.g
                key={`packet-${stepNum}`}
                initial={{ x: activePacket.from[0], y: activePacket.from[1], opacity: 0 }}
                animate={{
                  x: [activePacket.from[0], activePacket.to[0]],
                  y: [activePacket.from[1], activePacket.to[1]],
                  opacity: [0.2, 1, 1, 0.2],
                }}
                transition={{ duration: 1.5, repeat: Infinity, ease: "easeInOut" }}
              >
                <circle r="6" fill={activePacket.color} />
                <circle r="10" fill="none" stroke={activePacket.color} strokeWidth="1.2" opacity="0.4" />
              </motion.g>
            )}

            {showEscalation && (
              <motion.g
                initial={{ x: 385, y: 154 }}
                animate={{ x: [385, 385, 276], y: [154, 274, 274] }}
                transition={{ duration: 1.7, repeat: Infinity, ease: "easeInOut" }}
              >
                <circle r="6" fill="#9A5B13" />
              </motion.g>
            )}
          </svg>
        </div>

        {/* Live Stage Explanation & Memory Retrieval / Update Inspector */}
        <AnimatePresence mode="wait">
          {showEscalation ? (
            <motion.div
              key="handoff-panel"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.2 }}
              style={{
                marginTop: "0.9rem",
                padding: "1rem 1.15rem",
                borderRadius: "6px",
                background: "#FBF5EB",
                border: "1px solid rgba(154, 91, 19, 0.3)",
              }}
            >
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.4rem" }}>
                <strong style={{ fontSize: "0.95rem", color: "#171717" }}>
                  Human Handoff Branch: escalations bypass autonomous fixes
                </strong>
                <code className="inline-code">src/agent_service.py:208 · escalate_conversation()</code>
              </div>
              <p style={{ margin: 0, fontSize: "0.88rem", color: "#2E2E2E" }}>
                When <code className="inline-code">_classify_request()</code> detects keywords such as{" "}
                <code className="inline-code">refund</code>, <code className="inline-code">chargeback</code>, or{" "}
                <code className="inline-code">unlock</code>, the agent marks the ticket <code className="inline-code">Escalated</code> and creates a{" "}
                <code className="inline-code">Handoff</code> brief (<code className="inline-code">HO-*</code>) containing Maya&apos;s environment and all previously attempted troubleshooting steps.
              </p>
            </motion.div>
          ) : (
            <motion.div
              key={`stage-${stepNum}`}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.2 }}
              style={{
                marginTop: "0.9rem",
                padding: "1rem 1.15rem",
                borderRadius: "6px",
                background: "#FAFAF8",
                border: "1px solid #E5E5E5",
              }}
            >
              <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.45rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.55rem" }}>
                  {isPlaying && (
                    <span
                      style={{
                        width: "7px",
                        height: "7px",
                        borderRadius: "999px",
                        background: "#318C82",
                        display: "inline-block",
                      }}
                    />
                  )}
                  <strong style={{ fontSize: "0.95rem", color: "#171717" }}>{current.title}</strong>
                </div>
                <code className="inline-code">{current.codeRef}</code>
              </div>

              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.78rem",
                  color: "#203B63",
                  background: "#EEF3F9",
                  padding: "0.35rem 0.65rem",
                  borderRadius: "4px",
                  display: "inline-block",
                  marginBottom: "0.55rem",
                }}
              >
                Packet: {current.packetText}
              </div>

              <p style={{ margin: 0, fontSize: "0.9rem", color: "#2E2E2E" }}>{current.explanation}</p>

              {/* Show Retrieved Memories on Steps 5 & 6 */}
              {current.retrievedItems && (
                <div style={{ marginTop: "0.85rem", paddingTop: "0.75rem", borderTop: "1px solid #E5E5E5" }}>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", fontWeight: 600, color: "#203B63", marginBottom: "0.45rem" }}>
                    RETRIEVED CONTEXT FROM HINDSIGHT (READ BEFORE REASONING)
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))", gap: "0.45rem" }}>
                    {current.retrievedItems.map((item) => (
                      <div
                        key={item.text}
                        style={{
                          padding: "0.5rem 0.65rem",
                          background: "#FFFFFF",
                          border: "1px solid #E5E5E5",
                          borderLeft: "3px solid #203B63",
                          borderRadius: "4px",
                          fontSize: "0.8rem",
                        }}
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "var(--font-mono)", fontSize: "0.69rem", color: "#203B63" }}>
                          <span>{item.category}</span>
                          <span>score {item.score}</span>
                        </div>
                        <div style={{ color: "#171717", marginTop: "0.15rem" }}>{item.text}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Show Newly Retained Memory on Step 9 */}
              {current.retainedItem && (
                <div style={{ marginTop: "0.85rem", paddingTop: "0.75rem", borderTop: "1px solid #E5E5E5" }}>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", fontWeight: 600, color: "#318C82", marginBottom: "0.45rem" }}>
                    NEWLY RETAINED MEMORY WRITTEN AFTER INTERACTION (is_new=True)
                  </div>
                  <div
                    style={{
                      padding: "0.55rem 0.75rem",
                      background: "#EDF6F5",
                      border: "1px solid rgba(49, 140, 130, 0.3)",
                      borderLeft: "3px solid #318C82",
                      borderRadius: "4px",
                      fontSize: "0.82rem",
                    }}
                  >
                    <span className="pill pill-teal" style={{ marginRight: "0.5rem" }}>
                      NEW · {current.retainedItem.category}
                    </span>
                    <span style={{ color: "#171717" }}>{current.retainedItem.text}</span>
                    <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.71rem", color: "#666666", marginLeft: "0.5rem" }}>
                      ({current.retainedItem.source})
                    </span>
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <figcaption className="diagram-caption">
        <strong>Implementation note:</strong> All 7 orchestration stages and the Human Handoff branch exist in{" "}
        <code className="inline-code">src/agent_service.py</code> using deterministic Python rules and an in-memory store (
        <code className="inline-code">src/mock_data.py</code>). External Hindsight API calls and LLM synthesis are planned drop-in swaps behind{" "}
        <code className="inline-code">SupportAgentService</code>.
      </figcaption>
    </figure>
  );
}

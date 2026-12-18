import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

const SCENES = [
  {
    id: "day1",
    tab: "Session 1 · Day 1",
    modePill: "Context inside single session",
    modeClass: "pill-navy",
    customerMsg:
      "1.2GB 4K ProRes uploads stall at ~60% on CloudVault Desktop v4.2.1 (macOS 14.5 M3). Clearing the upload cache and turning off our VPN gave the exact same stall.",
    botMsg:
      "Thanks for checking both steps. We'll keep ticket ISS-1042 open and move to transport diagnostics next time you're back.",
    note: "Inside Session 1, the chat buffer holds Maya's OS, version, and failed steps.",
  },
  {
    id: "day3",
    tab: "Session 2 · Two Days Later",
    modePill: "Stateless · 0 recalled",
    modeClass: "pill-red",
    customerMsg: "My file uploads are failing again around 60%. What should I try next?",
    botMsg:
      "1. Which version of CloudVault and OS are you using? 2. Try clearing your local upload cache. 3. Try disabling your VPN and retrying.",
    note: "Without persistent memory, Session 2 opens an empty prompt buffer and repeats two failed steps.",
  },
];

export function ForgetfulBotVisual() {
  const [idx, setIdx] = useState(1);
  const current = SCENES[idx];

  return (
    <figure className="diagram-figure">
      <div className="diagram-header">
        <span className="diagram-title">Figure 1 · Stateless Continuity Breakdown</span>
        <div className="seg-group" role="tablist" aria-label="Session comparison">
          {SCENES.map((sc, i) => (
            <button
              key={sc.id}
              type="button"
              role="tab"
              aria-selected={idx === i}
              className={`ctrl-btn ${idx === i ? (i === 1 ? "active-red" : "primary") : ""}`}
              onClick={() => setIdx(i)}
            >
              {sc.tab}
            </button>
          ))}
        </div>
      </div>

      <div className="diagram-body">
        <AnimatePresence mode="wait">
          <motion.div
            key={current.id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2 }}
            style={{ display: "grid", gap: "0.75rem" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem" }}>
              <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.73rem", color: "#666666" }}>
                {current.tab}
              </span>
              <span className={`pill ${current.modeClass}`}>{current.modePill}</span>
            </div>

            <div
              style={{
                padding: "0.8rem 1rem",
                background: "#FAFAF8",
                border: "1px solid #E5E5E5",
                borderRadius: "4px",
                fontSize: "0.9rem",
              }}
            >
              <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", color: "#666666", marginBottom: "0.25rem" }}>
                MAYA PATEL (CUSTOMER)
              </div>
              {current.customerMsg}
            </div>

            <div
              style={{
                padding: "0.8rem 1rem",
                background: idx === 1 ? "#FBF0F0" : "#FFFFFF",
                border: idx === 1 ? "1px solid rgba(166, 52, 52, 0.28)" : "1px solid #E5E5E5",
                borderRadius: "4px",
                fontSize: "0.9rem",
              }}
            >
              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.7rem",
                  color: idx === 1 ? "#A63434" : "#203B63",
                  marginBottom: "0.25rem",
                }}
              >
                {idx === 1 ? "STATELESS CHATBOT (REPEATS FAILED FIXES)" : "CHATBOT (SESSION 1 BUFFER)"}
              </div>
              {current.botMsg}
            </div>
          </motion.div>
        </AnimatePresence>
      </div>

      <figcaption className="diagram-caption">{current.note}</figcaption>
    </figure>
  );
}

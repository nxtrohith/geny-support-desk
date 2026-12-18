import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Pause, Play, RotateCcw } from "lucide-react";

const STAGES = [
  {
    key: "INTERACTION",
    num: "01",
    color: "#203B63",
    title: "Interaction",
    short: "Raw conversation turn",
    bucket: "collected",
    description:
      "Customer writes in CONV-001: 'I'm trying to upload 1.2GB 4K ProRes video files using CloudVault Desktop v4.2.1 on macOS 14.5 (M3)... clearing cache and turning off VPN gave the exact same stall.'",
  },
  {
    key: "RETAIN",
    num: "02",
    color: "#318C82",
    title: "Retain",
    short: "Distill durable facts",
    bucket: "retained",
    description:
      "Instead of saving the entire transcript, SupportAgentService screens for secrets (SENSITIVE_PATTERNS) and distills compact facts: app version, OS, symptom, and failed troubleshooting outcomes.",
  },
  {
    key: "STORE",
    num: "03",
    color: "#318C82",
    title: "Store",
    short: "Write typed MemoryItem",
    bucket: "retained",
    description:
      "_add_memory() persists typed records (Environment, Issue History, Failed Fix, Preference) tagged with MemorySource provenance and is_new=True.",
  },
  {
    key: "RECALL",
    num: "04",
    color: "#203B63",
    title: "Recall",
    short: "Score & filter (>= 0.72)",
    bucket: "recalled",
    description:
      "Days later in CONV-002, _retrieve_relevant_memories() excludes superseded=True items, boosts Environment (+0.25) and Failed Fix (+0.22), and pulls only the top 5 relevant facts.",
  },
  {
    key: "REASON",
    num: "05",
    color: "#203B63",
    title: "Reason",
    short: "Avoid failed steps",
    bucket: "recalled",
    description:
      "_generate_memory_aware_response() inspects recalled facts and active_issue.resolutions where outcome == 'Failed', ruling out cache clear and VPN disable before drafting.",
  },
  {
    key: "RESPOND",
    num: "06",
    color: "#318C82",
    title: "Respond & Write Back",
    short: "Confirm + store outcome",
    bucket: "writeback",
    description:
      "When Maya confirms Chunked Transfer Mode + HTTP/3 OFF resolved the upload, ISS-1042 closes as Resolved and a new Verified Resolution fact is written back.",
  },
];

export function MemoryLifecycleVisual() {
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => {
      setIdx((p) => {
        if (p >= STAGES.length - 1) {
          setPlaying(false);
          return p;
        }
        return p + 1;
      });
    }, 2300);
    return () => clearInterval(t);
  }, [playing]);

  const active = STAGES[idx];

  return (
    <figure className="diagram-figure">
      <div className="diagram-header">
        <span className="diagram-title">
          Figure 3 · Hindsight Memory Lifecycle (Interaction → Retain → Store → Recall → Reason → Respond)
        </span>
        <div style={{ display: "flex", gap: "0.35rem" }}>
          <button
            type="button"
            className="ctrl-btn primary"
            onClick={() => {
              if (!playing && idx === STAGES.length - 1) setIdx(0);
              setPlaying((p) => !p);
            }}
          >
            {playing ? <Pause size={12} /> : <Play size={12} />}
            <span>{playing ? "Pause" : "Animate"}</span>
          </button>
          <button
            type="button"
            className="ctrl-btn"
            onClick={() => {
              setPlaying(false);
              setIdx(0);
            }}
          >
            <RotateCcw size={12} />
            <span>Reset</span>
          </button>
        </div>
      </div>

      <div className="diagram-body">
        {/* 6-Stage Selector Rail */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(105px, 1fr))",
            gap: "0.45rem",
            marginBottom: "1rem",
          }}
        >
          {STAGES.map((st, i) => {
            const isSelected = i === idx;
            return (
              <button
                key={st.key}
                type="button"
                onClick={() => {
                  setPlaying(false);
                  setIdx(i);
                }}
                style={{
                  textAlign: "left",
                  cursor: "pointer",
                  padding: "0.6rem 0.65rem",
                  borderRadius: "4px",
                  background: isSelected ? "#FFFFFF" : "#FAFAF8",
                  border: isSelected ? `1.5px solid ${st.color}` : "1px solid #E5E5E5",
                  position: "relative",
                }}
              >
                <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.67rem", fontWeight: 600, color: st.color }}>
                  {st.num} · {st.key}
                </div>
                <div style={{ fontSize: "0.75rem", color: "#666666", marginTop: "0.15rem", lineHeight: 1.3 }}>
                  {st.short}
                </div>
              </button>
            );
          })}
        </div>

        {/* Active Stage Summary */}
        <AnimatePresence mode="wait">
          <motion.div
            key={active.key}
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2 }}
            style={{
              padding: "0.85rem 1rem",
              background: "#FAFAF8",
              border: "1px solid #E5E5E5",
              borderLeft: `3px solid ${active.color}`,
              borderRadius: "4px",
              fontSize: "0.89rem",
              marginBottom: "1rem",
            }}
          >
            <strong style={{ color: "#171717" }}>{active.title}:</strong> {active.description}
          </motion.div>
        </AnimatePresence>

        {/* Four Information Categories Contrasted */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(175px, 1fr))",
            gap: "0.65rem",
          }}
        >
          <div
            style={{
              padding: "0.75rem",
              borderRadius: "4px",
              background: active.bucket === "collected" ? "#EEF3F9" : "#FFFFFF",
              border: active.bucket === "collected" ? "1px solid #203B63" : "1px solid #E5E5E5",
            }}
          >
            <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.68rem", fontWeight: 600, color: "#666666", marginBottom: "0.3rem" }}>
              1. COLLECTED IN CHAT
            </div>
            <div style={{ fontSize: "0.8rem", color: "#171717" }}>
              Full conversational wording, greetings, and timestamps inside <code className="inline-code">Message</code>.
            </div>
          </div>

          <div
            style={{
              padding: "0.75rem",
              borderRadius: "4px",
              background: active.bucket === "retained" ? "#EDF6F5" : "#FFFFFF",
              border: active.bucket === "retained" ? "1px solid #318C82" : "1px solid #E5E5E5",
            }}
          >
            <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.68rem", fontWeight: 600, color: "#318C82", marginBottom: "0.3rem" }}>
              2. RETAINED IN MEMORY
            </div>
            <div style={{ fontSize: "0.8rem", color: "#171717" }}>
              Compact <code className="inline-code">Environment</code> &amp; <code className="inline-code">Failed Fix</code> facts (<code className="inline-code">MEM-101..105</code>).
            </div>
          </div>

          <div
            style={{
              padding: "0.75rem",
              borderRadius: "4px",
              background: active.bucket === "recalled" ? "#EEF3F9" : "#FFFFFF",
              border: active.bucket === "recalled" ? "1px solid #203B63" : "1px solid #E5E5E5",
            }}
          >
            <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.68rem", fontWeight: 600, color: "#203B63", marginBottom: "0.3rem" }}>
              3. RETRIEVED NEXT SESSION
            </div>
            <div style={{ fontSize: "0.8rem", color: "#171717" }}>
              Only active memories scoring <code className="inline-code">&gt;= 0.72</code> (top 5, excluding superseded).
            </div>
          </div>

          <div
            style={{
              padding: "0.75rem",
              borderRadius: "4px",
              background: active.bucket === "writeback" ? "#EDF6F5" : "#FFFFFF",
              border: active.bucket === "writeback" ? "1px solid #318C82" : "1px solid #E5E5E5",
            }}
          >
            <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.68rem", fontWeight: 600, color: "#318C82", marginBottom: "0.3rem" }}>
              4. WRITTEN BACK AFTER FIX
            </div>
            <div style={{ fontSize: "0.8rem", color: "#171717" }}>
              New <code className="inline-code">Verified Resolution</code> tagged <code className="inline-code">is_new=True</code> on confirmation.
            </div>
          </div>
        </div>
      </div>

      <figcaption className="diagram-caption">
        In <code className="inline-code">geny-support-desk</code>, memory is modeled as structured{" "}
        <code className="inline-code">MemoryItem</code> and <code className="inline-code">ResolutionStep</code> records—not a generic vector database—so failed-step avoidance is explicit and inspectable.
      </figcaption>
    </figure>
  );
}

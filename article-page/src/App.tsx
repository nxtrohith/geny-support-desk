import { useEffect, useState } from "react";
import { MotionConfig, motion, useScroll, useSpring } from "framer-motion";
import { ArrowUpRight } from "lucide-react";
import { AgentWorkflowAnimation } from "./components/AgentWorkflowAnimation";
import { CodeBlock } from "./components/CodeBlock";
import { ForgetfulBotVisual } from "./components/ForgetfulBotVisual";
import { MemoryLifecycleVisual } from "./components/MemoryLifecycleVisual";
import { SafetyEscalationVisual } from "./components/SafetyEscalationVisual";
import { ThreeInteractionsStory } from "./components/ThreeInteractionsStory";
import {
  ARTICLE_SECTIONS,
  CORRECT_FACT_CODE_LINES,
  ORCHESTRATION_CODE_LINES,
  RETRIEVE_CODE_LINES,
} from "./data/articleData";

export function App() {
  const [activeSection, setActiveSection] = useState("problem");
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 180, damping: 28, restDelta: 0.001 });

  useEffect(() => {
    const elements = ARTICLE_SECTIONS.map((s) => document.getElementById(s.id)).filter(
      (el): el is HTMLElement => el !== null
    );
    if (!elements.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]?.target.id) {
          setActiveSection(visible[0].target.id);
        }
      },
      { rootMargin: "-20% 0px -65% 0px", threshold: 0.05 }
    );

    elements.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div style={{ minHeight: "100vh", background: "var(--bg)" }}>
        {/* Reading Progress Bar */}
        <div className="progress-track" aria-hidden="true">
          <motion.div className="progress-fill" style={{ scaleX }} />
        </div>

        {/* Publication Header */}
        <header className="pub-header">
          <div className="pub-header-inner">
            <a href="#top" className="pub-brand">
              <span className="pub-brand-mark">G</span>
              <span>Geny Support Desk · Engineering Notes</span>
            </a>
            <nav className="pub-nav" aria-label="Primary navigation">
              <a href="#workflow">Agent Workflow</a>
              <a href="#hindsight">Hindsight Memory</a>
              <a href="#three-interactions">Case Study</a>
              <a
                href="https://github.com/vectorize-io/hindsight"
                target="_blank"
                rel="noreferrer"
                style={{ display: "inline-flex", alignItems: "center", gap: "0.2rem", color: "var(--navy)" }}
              >
                <span>Hindsight GitHub</span>
                <ArrowUpRight size={13} />
              </a>
            </nav>
          </div>
        </header>

        {/* Mobile Section Bar */}
        <div className="mobile-toc" role="navigation" aria-label="Section quick links">
          {ARTICLE_SECTIONS.map((s) => (
            <a
              key={s.id}
              href={`#${s.id}`}
              className={`mobile-toc-link ${activeSection === s.id ? "active" : ""}`}
            >
              {s.number}. {s.shortTitle}
            </a>
          ))}
        </div>

        {/* Editorial Hero */}
        <section id="top" className="hero-wrap">
          <div className="hero-grid">
            <div>
              <div className="hero-kicker">ENGINEERING CASE STUDY · PERSISTENT AGENT MEMORY</div>
              <h1 className="hero-title">
                I Built an AI Support Agent That Remembers with Hindsight
              </h1>
              <p className="hero-subtitle">
                What happens when an AI support agent can recall previous customer issues,
                understand failed troubleshooting attempts, and carry useful context into the next
                conversation?
              </p>
              <div className="hero-meta-row">
                <span>7 min read (~1,500 words)</span>
                <span>·</span>
                <span>Source: geny-support-desk</span>
                <span>·</span>
                <span>Python · Streamlit · Hindsight Memory Model</span>
              </div>
            </div>

            {/* Restrained Editorial Continuity Diagram */}
            <aside className="hero-visual-box" aria-label="Memory continuity summary">
              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "0.69rem",
                  fontWeight: 600,
                  letterSpacing: "0.06em",
                  color: "var(--navy)",
                  marginBottom: "0.75rem",
                }}
              >
                CROSS-SESSION CONTINUITY MODEL
              </div>

              <svg viewBox="0 0 380 185" style={{ width: "100%", height: "auto", display: "block" }}>
                <rect x="6" y="10" width="140" height="58" rx="4" fill="#FAFAF8" stroke="#E5E5E5" />
                <text x="16" y="30" fontFamily="JetBrains Mono, monospace" fontSize="9" fill="#666666">
                  SESSION 1 · CONV-001
                </text>
                <text x="16" y="47" fontFamily="Inter, sans-serif" fontSize="11" fontWeight="600" fill="#171717">
                  Cache &amp; VPN Failed
                </text>
                <text x="16" y="60" fontFamily="JetBrains Mono, monospace" fontSize="9" fill="#A63434">
                  RES-201, RES-202
                </text>

                <rect x="234" y="10" width="140" height="58" rx="4" fill="#EDF6F5" stroke="#318C82" />
                <text x="244" y="30" fontFamily="JetBrains Mono, monospace" fontSize="9" fill="#318C82">
                  SESSION 2 · CONV-002
                </text>
                <text x="244" y="47" fontFamily="Inter, sans-serif" fontSize="11" fontWeight="600" fill="#171717">
                  Skips Failed Fixes
                </text>
                <text x="244" y="60" fontFamily="JetBrains Mono, monospace" fontSize="9" fill="#318C82">
                  Chunked + HTTP/3 OFF
                </text>

                <rect x="92" y="114" width="196" height="60" rx="4" fill="#EEF3F9" stroke="#203B63" />
                <text x="104" y="134" fontFamily="JetBrains Mono, monospace" fontSize="9" fontWeight="600" fill="#203B63">
                  HINDSIGHT MEMORY BANK
                </text>
                <text x="104" y="151" fontFamily="Inter, sans-serif" fontSize="11" fontWeight="600" fill="#171717">
                  Environment + Failed Fix
                </text>
                <text x="104" y="164" fontFamily="JetBrains Mono, monospace" fontSize="9" fill="#666666">
                  cust_maya · Desktop v4.2.1
                </text>

                <path d="M76,68 L76,144 L90,144" fill="none" stroke="#203B63" strokeWidth="1.4" />
                <path d="M290,144 L304,144 L304,70" fill="none" stroke="#318C82" strokeWidth="1.4" />
              </svg>
            </aside>
          </div>
        </section>

        {/* Two-Column Editorial Article Body */}
        <div className="article-layout">
          {/* Sticky Table of Contents */}
          <aside className="toc-rail" aria-label="Table of contents">
            <div className="toc-heading">Contents</div>
            <ul className="toc-list">
              {ARTICLE_SECTIONS.map((sec) => {
                const isActive = activeSection === sec.id;
                return (
                  <li key={sec.id} className="toc-item">
                    {isActive && (
                      <motion.span
                        layoutId="toc-bar"
                        className="toc-bar"
                        transition={{ type: "spring", stiffness: 320, damping: 32 }}
                      />
                    )}
                    <a href={`#${sec.id}`} className={`toc-link ${isActive ? "active" : ""}`}>
                      <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.7rem", color: "#888888" }}>
                        {sec.number}
                      </span>
                      <span>{sec.shortTitle}</span>
                    </a>
                  </li>
                );
              })}
            </ul>
          </aside>

          {/* Main Reading Column */}
          <main className="article-column">
            {/* Section 1 */}
            <section id="problem" className="editorial-section">
              <div className="section-kicker">01 · THE PROBLEM</div>
              <h2 className="section-title">Why Conventional Chatbots Forget</h2>

              <div className="two-col-editorial">
                <div>
                  <p>
                    Imagine video editor Maya Patel contacting support because 1.2GB 4K ProRes
                    uploads stall around 60% in CloudVault Desktop. During her first chat, she shares
                    her app version (<code className="inline-code">v4.2.1</code>), her OS (
                    <code className="inline-code">macOS 14.5</code> on Apple Silicon M3), and
                    confirms that clearing her local cache and turning off her studio VPN did not
                    resolve the stall.
                  </p>
                  <p>
                    Two days later, she opens a new support session. A stateless chatbot greets her
                    as a stranger, asks for her OS and app version again, and recommends clearing
                    the upload cache and disabling her VPN—the exact two steps that already failed.
                  </p>
                </div>

                <aside className="side-note-box">
                  <div className="side-note-label">Why Chat History Isn&apos;t Enough</div>
                  <p style={{ margin: 0, fontSize: "0.88rem", color: "#2E2E2E" }}>
                    Even when raw transcripts are stuffed into a context window, critical outcomes
                    —like <em>which troubleshooting step failed</em>—get buried across separate
                    sessions, tickets, and devices. Support continuity requires structured,
                    customer-specific memory rather than longer logs.
                  </p>
                </aside>
              </div>

              <ForgetfulBotVisual />
            </section>

            {/* Section 2 */}
            <section id="solution" className="editorial-section">
              <div className="section-kicker">02 · INTRODUCING THE SOLUTION</div>
              <h2 className="section-title">Remembering What Matters for the Next Problem</h2>

              <p>
                To solve cross-session amnesia, I built <strong>Geny Support Desk</strong>, a
                persistent-memory customer support prototype modeled around{" "}
                <a href="https://hindsight.vectorize.io/" target="_blank" rel="noreferrer">
                  Hindsight
                </a>
                . Instead of replaying old transcripts, the agent tracks typed facts and explicit
                troubleshooting outcomes behind a clean Python boundary (
                <code className="inline-code">SupportAgentService</code>).
              </p>

              <p>
                Across separate sessions, the implemented system remembers customer environments and
                issue history (<code className="inline-code">Customer</code>,{" "}
                <code className="inline-code">Issue</code>,{" "}
                <code className="inline-code">MemoryItem</code>), records every attempted{" "}
                <code className="inline-code">ResolutionStep</code> as{" "}
                <code className="inline-code">Failed</code>,{" "}
                <code className="inline-code">Worked</code>, or{" "}
                <code className="inline-code">Pending</code>, avoids recommending previously failed
                steps, updates memory after each turn, and escalates sensitive or unresolved requests
                to human specialists.
              </p>

              <blockquote className="pull-quote">
                The agent doesn&apos;t simply remember conversations. It remembers what matters for
                solving the next problem.
              </blockquote>
            </section>

            {/* Section 3: Advanced Agent Workflow Animation */}
            <section id="workflow" className="editorial-section">
              <div className="section-kicker">03 · SYSTEM ARCHITECTURE &amp; EXECUTION FLOW</div>
              <h2 className="section-title">Inside a Single Support Turn</h2>

              <p>
                The repository separates the <strong>Streamlit</strong> interface (
                <code className="inline-code">app.py</code>,{" "}
                <code className="inline-code">src/ui/*</code>) from agent orchestration (
                <code className="inline-code">src/agent_service.py</code>) through typed dataclasses
                in <code className="inline-code">src/models.py</code>. In the current prototype,
                persistence uses a deterministic in-memory store (
                <code className="inline-code">src/mock_data.py</code>) so the full workflow can run
                and be tested offline; live FastAPI endpoints, PostgreSQL storage, a Next.js
                frontend, and an external LLM call are designed as drop-in replacements behind{" "}
                <code className="inline-code">SupportAgentService</code>.
              </p>

              <AgentWorkflowAnimation />

              <CodeBlock {...ORCHESTRATION_CODE_LINES} />
            </section>

            {/* Section 4: Hindsight Memory Lifecycle */}
            <section id="hindsight" className="editorial-section">
              <div className="section-kicker">04 · CORE INNOVATION</div>
              <h2 className="section-title">The Hindsight Persistent-Memory Loop</h2>

              <p>
                Rather than treating memory as an undifferentiated pile of chat chunks,{" "}
                <a href="https://github.com/vectorize-io/hindsight" target="_blank" rel="noreferrer">
                  Hindsight
                </a>{" "}
                structures{" "}
                <a href="https://vectorize.io/what-is-agent-memory" target="_blank" rel="noreferrer">
                  agent memory
                </a>{" "}
                around selective retention and relevance-scored recall. In{" "}
                <code className="inline-code">src/models.py</code>, each{" "}
                <code className="inline-code">MemoryItem</code> carries a category (
                <code className="inline-code">Environment</code>,{" "}
                <code className="inline-code">Preference</code>,{" "}
                <code className="inline-code">Issue History</code>,{" "}
                <code className="inline-code">Failed Fix</code>,{" "}
                <code className="inline-code">Verified Resolution</code>, or{" "}
                <code className="inline-code">Constraint</code>), a provenance{" "}
                <code className="inline-code">MemorySource</code>, an optional{" "}
                <code className="inline-code">issue_id</code>, and a{" "}
                <code className="inline-code">superseded</code> flag.
              </p>

              <MemoryLifecycleVisual />

              <p>
                Before generating a response,{" "}
                <code className="inline-code">_retrieve_relevant_memories()</code> excludes
                superseded items, combines query token overlap with category boosts, and keeps at
                most the top 5 active memories scoring at least{" "}
                <code className="inline-code">0.72</code>:
              </p>

              <CodeBlock {...RETRIEVE_CODE_LINES} />
            </section>

            {/* Section 5: Three-Interaction Customer Story */}
            <section id="three-interactions" className="editorial-section">
              <div className="section-kicker">05 · CASE STUDY</div>
              <h2 className="section-title">Three Interactions, One Customer</h2>

              <p>
                To test cross-session recall cleanly, the repository ships a seeded three-stage
                scenario for <strong>Maya Patel</strong> (<code className="inline-code">cust_maya</code>)
                alongside a sidebar toggle (<strong>Enable Hindsight Memory</strong>) that switches
                between persistent memory and a stateless baseline.
              </p>

              <ThreeInteractionsStory />
            </section>

            {/* Section 6: Safety & Human Handoff */}
            <section id="safety" className="editorial-section">
              <div className="section-kicker">06 · SAFETY &amp; RELIABILITY</div>
              <h2 className="section-title">Guardrails, Fact Corrections, and Human Handoff</h2>

              <p>
                Persistent memory only works if stale facts can be corrected, sensitive credentials
                stay out of storage, and consequential actions wait for human approval.{" "}
                <code className="inline-code">SupportAgentService</code> enforces these boundaries
                explicitly before and after reasoning.
              </p>

              <SafetyEscalationVisual />

              <CodeBlock {...CORRECT_FACT_CODE_LINES} />
            </section>

            {/* Section 7: Numbered Engineering Lessons */}
            <section id="lessons" className="editorial-section">
              <div className="section-kicker">07 · ENGINEERING LESSONS</div>
              <h2 className="section-title">Design Trade-offs from the Codebase</h2>

              <p>
                Building and testing <code className="inline-code">geny-support-desk</code> revealed
                five concrete lessons visible directly in the data model and service logic:
              </p>

              <div className="insights-list">
                {[
                  {
                    num: "01",
                    title: "Persistent Memory vs. Raw Conversation History",
                    desc: "Distilling interactions into typed MemoryItem records and ResolutionStep entries keeps cross-session context compact instead of replaying noisy transcripts.",
                  },
                  {
                    num: "02",
                    title: "Relevance Scoring for Short Follow-Ups",
                    desc: "Returning customers write terse prompts like 'uploads still failing.' Boosting Environment (+0.25) and Failed Fix (+0.22) ensures critical constraints pass the 0.72 threshold.",
                  },
                  {
                    num: "03",
                    title: "Deterministic Failed-Step Avoidance",
                    desc: "Tracking explicit StepOutcome states ('Failed', 'Worked', 'Pending') on ResolutionStep guarantees the agent does not re-suggest failed steps.",
                  },
                  {
                    num: "04",
                    title: "Superseding Outdated Facts Instead of Deleting",
                    desc: "When customers upgrade software or correct a record via correct_memory_fact(), setting superseded=True preserves auditability while keeping active recall clean.",
                  },
                  {
                    num: "05",
                    title: "Balancing Utility with Privacy Guardrails",
                    desc: "Running SENSITIVE_PATTERNS before memory retention prevents API keys, passwords, and payment-card sequences from entering persistent storage.",
                  },
                ].map((item) => (
                  <div key={item.num} className="insight-row">
                    <div className="insight-num">{item.num}</div>
                    <div>
                      <h3 className="insight-title">{item.title}</h3>
                      <p className="insight-desc">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* Section 8: What's Next & References */}
            <section id="whats-next" className="editorial-section">
              <div className="section-kicker">08 · WHAT&apos;S NEXT</div>
              <h2 className="section-title">From Prototype to Production Stack</h2>

              <p>
                Separating the current deterministic prototype from planned production capabilities
                keeps the engineering roadmap grounded:
              </p>

              <div className="split-comparison">
                <div className="split-col">
                  <div style={{ marginBottom: "0.55rem" }}>
                    <span className="pill pill-teal">Implemented Today</span>
                  </div>
                  <p style={{ margin: 0, fontSize: "0.9rem", color: "#2E2E2E" }}>
                    Streamlit workspace (<code className="inline-code">app.py</code>), typed{" "}
                    <code className="inline-code">src/models.py</code> contracts, deterministic
                    Hindsight-modeled scoring &amp; retention,{" "}
                    <code className="inline-code">superseded</code> fact corrections, secret
                    screening, Markdown escalation briefs, and automated{" "}
                    <code className="inline-code">pytest</code> /{" "}
                    <code className="inline-code">AppTest</code> verification.
                  </p>
                </div>

                <div className="split-col">
                  <div style={{ marginBottom: "0.55rem" }}>
                    <span className="pill pill-navy">Planned Production Swap</span>
                  </div>
                  <p style={{ margin: 0, fontSize: "0.9rem", color: "#2E2E2E" }}>
                    Live Hindsight server (<code className="inline-code">retain</code>,{" "}
                    <code className="inline-code">recall</code>,{" "}
                    <code className="inline-code">reflect</code>), external LLM reasoning behind{" "}
                    <code className="inline-code">SupportAgentService</code>, FastAPI endpoints,
                    PostgreSQL persistence for tickets and handoffs, and an optional Next.js console.
                  </p>
                </div>
              </div>

              <blockquote className="pull-quote">
                An AI support agent becomes more useful when every interaction makes its next
                interaction better.
              </blockquote>

              <div className="references-box">
                <div className="section-kicker">REFERENCES &amp; SOURCE LINKS</div>
                <ul className="ref-list">
                  <li className="ref-item">
                    <span>Hindsight Open-Source Repository</span>
                    <a
                      href="https://github.com/vectorize-io/hindsight"
                      target="_blank"
                      rel="noreferrer"
                    >
                      github.com/vectorize-io/hindsight
                    </a>
                  </li>
                  <li className="ref-item">
                    <span>Hindsight Official Documentation</span>
                    <a href="https://hindsight.vectorize.io/" target="_blank" rel="noreferrer">
                      hindsight.vectorize.io
                    </a>
                  </li>
                  <li className="ref-item">
                    <span>Vectorize: What Is Agent Memory?</span>
                    <a
                      href="https://vectorize.io/what-is-agent-memory"
                      target="_blank"
                      rel="noreferrer"
                    >
                      vectorize.io/what-is-agent-memory
                    </a>
                  </li>
                  <li className="ref-item">
                    <span>Geny Support Desk Source Files</span>
                    <code className="inline-code">
                      app.py · src/agent_service.py · src/models.py · tests/test_agent_service.py
                    </code>
                  </li>
                </ul>
              </div>
            </section>
          </main>
        </div>
      </div>
    </MotionConfig>
  );
}

export default App;

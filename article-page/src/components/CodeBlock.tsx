import { useState, type ReactNode } from "react";
import { Check, Copy } from "lucide-react";

interface CodeBlockProps {
  filename: string;
  symbol: string;
  code: string;
  startLine?: number;
  highlightLines?: number[];
  note?: string;
}

const PYTHON_KEYWORDS = new Set([
  "def",
  "self",
  "return",
  "if",
  "else",
  "elif",
  "for",
  "in",
  "and",
  "or",
  "not",
  "is",
  "None",
  "True",
  "False",
  "raise",
  "any",
  "list",
  "tuple",
  "set",
  "str",
  "float",
  "Optional",
]);

function highlightPythonLine(line: string): ReactNode[] {
  const commentIdx = line.indexOf("#");
  const codePart = commentIdx >= 0 ? line.slice(0, commentIdx) : line;
  const commentPart = commentIdx >= 0 ? line.slice(commentIdx) : "";

  const tokens = codePart.split(/("[^"]*"|'[^']*'|\b[A-Za-z_][A-Za-z0-9_]*\b|\b\d+(?:\.\d+)?\b)/g);

  const nodes: ReactNode[] = tokens.map((tok, i) => {
    if (!tok) return null;
    if ((tok.startsWith('"') && tok.endsWith('"')) || (tok.startsWith("'") && tok.endsWith("'"))) {
      return (
        <span key={i} className="tok-str">
          {tok}
        </span>
      );
    }
    if (PYTHON_KEYWORDS.has(tok)) {
      return (
        <span key={i} className="tok-kw">
          {tok}
        </span>
      );
    }
    if (/^\d+(?:\.\d+)?$/.test(tok)) {
      return (
        <span key={i} className="tok-num">
          {tok}
        </span>
      );
    }
    return tok;
  });

  if (commentPart) {
    nodes.push(
      <span key="cmt" className="tok-cmt">
        {commentPart}
      </span>
    );
  }
  return nodes;
}

export function CodeBlock({
  filename,
  symbol,
  code,
  startLine = 1,
  highlightLines = [],
  note,
}: CodeBlockProps) {
  const [copied, setCopied] = useState(false);
  const lines = code.split("\n");
  const highlightSet = new Set(highlightLines);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <figure className="code-figure">
      <div className="code-header">
        <div className="code-path">
          <strong style={{ color: "#171717" }}>{filename}</strong>
          <span>·</span>
          <span>{symbol}</span>
          <span>·</span>
          <span>
            L{startLine}–L{startLine + lines.length - 1}
          </span>
        </div>
        <button
          type="button"
          className="ctrl-btn"
          onClick={handleCopy}
          aria-label={`Copy ${symbol} from ${filename}`}
        >
          {copied ? <Check size={12} color="#318C82" /> : <Copy size={12} />}
          <span>{copied ? "Copied" : "Copy"}</span>
        </button>
      </div>

      <div className="code-scroll">
        {lines.map((line, idx) => {
          const ln = startLine + idx;
          const isHighlighted = highlightSet.has(ln);
          return (
            <div key={ln} className={`code-line ${isHighlighted ? "highlighted" : ""}`}>
              <span className="code-ln">{ln}</span>
              <span>{highlightPythonLine(line)}</span>
            </div>
          );
        })}
      </div>

      {note && <figcaption className="code-note">{note}</figcaption>}
    </figure>
  );
}

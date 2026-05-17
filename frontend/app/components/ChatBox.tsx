"use client";

import { useState, useRef } from "react";

interface Props {
  docsRefreshKey: number;
}

export default function ChatBox({ docsRefreshKey }: Props) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [documents, setDocuments] = useState<string[]>([]);
  const prevKeyRef = useRef(docsRefreshKey);

  if (prevKeyRef.current !== docsRefreshKey) {
    prevKeyRef.current = docsRefreshKey;
    fetch("/api/documents")
      .then((r) => r.json())
      .then((d) => setDocuments(d.documents || []));
  }

  const ask = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setAnswer("");
    setSources([]);

    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();
    setAnswer(data.answer);
    setSources(data.sources || []);
    setLoading(false);
  };

  return (
    <>
      <style>{`
        .chat-card {
          background: rgba(255,255,255,0.72);
          backdrop-filter: blur(18px);
          border: 1.5px solid rgba(56,189,178,0.2);
          border-radius: 20px;
          padding: 28px 32px;
          box-shadow: 0 4px 32px rgba(20,184,166,0.08);
        }
        .chat-label {
          font-size: 13px;
          font-weight: 600;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          color: #0d9488;
          margin-bottom: 6px;
        }
        .chat-title {
          font-family: 'Georgia', serif;
          font-size: 22px;
          font-weight: 700;
          color: #134e4a;
          margin-bottom: 20px;
        }
        .docs-row {
          display: flex;
          flex-wrap: wrap;
          gap: 7px;
          margin-bottom: 20px;
          padding: 12px 16px;
          background: rgba(240,253,250,0.7);
          border-radius: 12px;
          border: 1px solid rgba(20,184,166,0.15);
        }
        .docs-row-label {
          font-size: 12px;
          color: #0d9488;
          font-weight: 500;
          width: 100%;
          margin-bottom: 4px;
        }
        .doc-chip {
          font-size: 12px;
          font-weight: 500;
          padding: 4px 12px;
          border-radius: 100px;
          background: linear-gradient(135deg, rgba(20,184,166,0.15), rgba(14,165,233,0.15));
          color: #0f766e;
          border: 1px solid rgba(20,184,166,0.25);
        }
        .input-row {
          display: flex;
          gap: 10px;
          margin-bottom: 20px;
        }
        .chat-input {
          flex: 1;
          border: 1.5px solid rgba(20,184,166,0.3);
          border-radius: 14px;
          padding: 13px 18px;
          font-size: 14px;
          color: #134e4a;
          background: rgba(240,253,250,0.5);
          outline: none;
          transition: all 0.2s;
          font-family: inherit;
        }
        .chat-input::placeholder {
          color: #99f6e4;
        }
        .chat-input:focus {
          border-color: #14b8a6;
          background: rgba(240,253,250,0.9);
          box-shadow: 0 0 0 3px rgba(20,184,166,0.12);
        }
        .ask-btn {
          background: linear-gradient(135deg, #14b8a6 0%, #0ea5e9 100%);
          color: white;
          font-size: 14px;
          font-weight: 600;
          padding: 13px 28px;
          border-radius: 14px;
          border: none;
          cursor: pointer;
          letter-spacing: 0.03em;
          box-shadow: 0 4px 16px rgba(14,165,233,0.25);
          transition: all 0.2s;
          white-space: nowrap;
        }
        .ask-btn:hover:not(:disabled) {
          transform: translateY(-1px);
          box-shadow: 0 6px 24px rgba(14,165,233,0.35);
        }
        .ask-btn:disabled {
          opacity: 0.65;
          cursor: not-allowed;
        }
        .answer-box {
          border-top: 1.5px solid rgba(20,184,166,0.15);
          padding-top: 22px;
        }
        .answer-label {
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.1em;
          text-transform: uppercase;
          color: #5eead4;
          margin-bottom: 10px;
        }
        .answer-text {
          font-size: 15px;
          line-height: 1.85;
          color: #134e4a;
          white-space: pre-wrap;
        }
        .sources-row {
          margin-top: 16px;
          display: flex;
          align-items: center;
          gap: 8px;
          flex-wrap: wrap;
        }
        .sources-label {
          font-size: 11px;
          color: #99f6e4;
          font-weight: 500;
        }
        .source-chip {
          font-size: 11px;
          padding: 3px 10px;
          border-radius: 100px;
          background: rgba(14,165,233,0.1);
          color: #0369a1;
          border: 1px solid rgba(14,165,233,0.2);
        }
        .loading-dots {
          display: inline-flex;
          gap: 5px;
          align-items: center;
          padding: 16px 0;
        }
        .dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: linear-gradient(135deg, #14b8a6, #0ea5e9);
          animation: bounce 1.2s infinite ease-in-out;
        }
        .dot:nth-child(2) { animation-delay: 0.2s; }
        .dot:nth-child(3) { animation-delay: 0.4s; }
        @keyframes bounce {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
          40% { transform: scale(1); opacity: 1; }
        }
      `}</style>

      <div className="chat-card">
        <div className="chat-label">智能问答</div>
        <div className="chat-title">问问你的文档</div>

        {documents.length > 0 && (
          <div className="docs-row">
            <div className="docs-row-label">已索引文档</div>
            {documents.map((d, i) => (
              <span key={i} className="doc-chip" style={{display:"flex", alignItems:"center", gap:"6px"}}>
                📄 {d}
                <button
                  onClick={async () => {
                    await fetch(`/api/documents/${encodeURIComponent(d)}`, { method: "DELETE" });
                    fetch("/api/documents").then(r => r.json()).then(data => setDocuments(data.documents || []));
                  }}
                  style={{
                    background: "none", border: "none", cursor: "pointer",
                    color: "#0d9488", fontWeight: "bold", fontSize: "14px", lineHeight: 1
                  }}
                  title="删除此文档"
                >×</button>
              </span>
            ))}
          </div>
        )}

        <div className="input-row">
          <input
            className="chat-input"
            placeholder="输入你的问题，按 Enter 发送..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
          />
          <button className="ask-btn" onClick={ask} disabled={loading}>
            {loading ? "思考中" : "提问 →"}
          </button>
        </div>

        {loading && (
          <div className="answer-box">
            <div className="answer-label">回答</div>
            <div className="loading-dots">
              <div className="dot" />
              <div className="dot" />
              <div className="dot" />
            </div>
          </div>
        )}

        {answer && !loading && (
          <div className="answer-box">
            <div className="answer-label">回答</div>
            <div className="answer-text">{answer}</div>
            {sources.length > 0 && (
              <div className="sources-row">
                <span className="sources-label">参考来源</span>
                {sources.map((s, i) => (
                  <span key={i} className="source-chip">{s}</span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}

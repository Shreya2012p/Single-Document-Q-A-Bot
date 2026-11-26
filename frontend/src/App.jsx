
import React, { useEffect, useRef, useState } from "react";
import {
  Activity, ArrowRight, Bot, BookOpen, BrainCircuit, CheckCircle2,
  ChevronRight, CircleHelp, Clock3, Database, FileText, FileUp,
  GitBranch, LayoutDashboard, LoaderCircle, Menu, MessageSquare,
  Plus, Search, Send, Settings, ShieldCheck, Sparkles, Trash2,
  UploadCloud, User, Workflow, X, Zap
} from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function api(path, options = {}) {
  const response = await fetch(API + path, options);
  const data = await response.json().catch(() => ({ detail: "Invalid server response" }));
  if (!response.ok) throw Error(data.detail || `HTTP ${response.status}`);
  return data;
}

const navItems = [
  { id: "overview", label: "Overview", icon: LayoutDashboard, group: "WORKSPACE" },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "assistant", label: "AI Assistant", icon: MessageSquare },
  { id: "pipeline", label: "RAG Pipeline", icon: GitBranch, group: "INTELLIGENCE" },
  { id: "agent", label: "Agent & Automation", icon: Workflow }
];

function StatCard({ icon: Icon, label, value, detail, color }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span className={`stat-icon ${color}`}><Icon size={19} /></span>
        <span className="stat-detail">{detail}</span>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);
  const [doc, setDoc] = useState(null);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [chatId, setChatId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);
  const [menu, setMenu] = useState(false);
  const [active, setActive] = useState("overview");

  const fileRef = useRef(null);
  const bottom = useRef(null);

  async function refresh() {
    try {
      const [h, d] = await Promise.all([api("/health"), api("/documents")]);
      setHealth(h);
      setDoc(d.documents?.[0] || null);
      setError("");
    } catch (e) {
      setHealth(null);
      setError(e.message);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function upload(file) {
    if (!file) return;
    setError("");
    setUploading(true);
    setMessages([]);
    setChatId(null);

    try {
      const form = new FormData();
      form.append("file", file);
      const data = await api("/documents/upload", {
        method: "POST",
        body: form
      });
      setDoc(data);
      setMessages([{
        role: "assistant",
        content: `${data.filename} is indexed. I created ${data.chunks} chunks. You can now ask questions grounded in this document.`
      }]);
      setActive("assistant");
      await refresh();
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function send() {
    const q = question.trim();
    if (q.length < 3 || busy || !doc) return;

    setQuestion("");
    setBusy(true);
    setError("");
    setMessages(previous => [...previous, { role: "user", content: q }]);

    try {
      const data = await api("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: q,
          document_id: doc.document_id,
          chat_id: chatId
        })
      });
      setChatId(data.chat_id);
      setMessages(previous => [...previous, { role: "assistant", ...data }]);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!doc || !window.confirm("Delete this document and its vectors?")) return;
    try {
      await api(`/documents/${doc.document_id}`, { method: "DELETE" });
      setDoc(null);
      setMessages([]);
      setChatId(null);
      await refresh();
      setActive("documents");
    } catch (e) {
      setError(e.message);
    }
  }

  function newChat() {
    setChatId(null);
    setMessages(doc ? [{
      role: "assistant",
      content: `Ready to answer questions about ${doc.filename}.`
    }] : []);
    setActive("assistant");
  }

  const online = health?.status === "ok";
  const model = health?.llm_model || "Not reported";
  const count = health?.vector_count ?? doc?.chunks ?? 0;

  function goTo(id) {
    setActive(id);
    setMenu(false);
    setError("");
  }

  function UploadPanel() {
    return (
      <div
        className={`upload-zone ${drag ? "drag" : ""}`}
        onDragOver={e => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={e => {
          e.preventDefault();
          setDrag(false);
          upload(e.dataTransfer.files?.[0]);
        }}
      >
        <input
          ref={fileRef}
          type="file"
          accept=".pdf,.txt"
          hidden
          onChange={e => upload(e.target.files?.[0])}
        />
        <div className="upload-illustration"><UploadCloud size={34} /></div>
        <span className="eyebrow">KNOWLEDGE INGESTION</span>
        <h2>{uploading ? "Processing your document..." : "Bring your knowledge in."}</h2>
        <p>Upload a PDF or text file and let DocuMind transform it into searchable knowledge.</p>
        <button className="btn-primary" disabled={uploading} onClick={() => fileRef.current?.click()}>
          {uploading ? <LoaderCircle className="spin" /> : <FileUp size={17} />}
          {uploading ? "Indexing document..." : "Choose a document"}
        </button>
        <div className="upload-meta">
          <span><FileText size={14} /> PDF</span>
          <span><FileText size={14} /> TXT</span>
          <span>Maximum {health?.max_file_mb || 20} MB</span>
        </div>
      </div>
    );
  }

  function DocumentCard() {
    if (!doc) {
      return (
        <div className="empty-document">
          <FileText size={30} />
          <h3>No document indexed yet</h3>
          <p>Upload your first document to start building your knowledge base.</p>
          <button className="btn-primary" onClick={() => fileRef.current?.click()}>
            <UploadCloud size={16} /> Upload document
          </button>
        </div>
      );
    }

    return (
      <div className="document-card">
        <div className="document-symbol"><FileText size={25} /></div>
        <div className="document-info">
          <strong>{doc.filename}</strong>
          <span>{doc.chunks} indexed chunks · Document ready</span>
          <span className="document-id">ID: {doc.document_id}</span>
        </div>
        <span className="status-pill"><CheckCircle2 size={13} /> Indexed</span>
        <button className="icon-button danger" title="Delete document" onClick={remove}>
          <Trash2 size={17} />
        </button>
      </div>
    );
  }

  function ChatPanel() {
    return (
      <div className="chat-layout">
        <div className="chat-document">
          <div className="document-symbol"><FileText size={20} /></div>
          <div className="document-info">
            <strong>{doc?.filename || "No active document"}</strong>
            <span>{doc ? `${doc.chunks} chunks available for retrieval` : "Upload a document to begin"}</span>
          </div>
          {doc && <span className="status-pill"><CheckCircle2 size={13} /> Ready</span>}
          <button className="icon-button" onClick={newChat} title="New chat"><Plus size={18} /></button>
        </div>

        <div className="chat-messages">
          {!messages.length && (
            <div className="chat-welcome">
              <div className="welcome-bot"><BrainCircuit size={32} /></div>
              <h2>Your document, understood.</h2>
              <p>Ask a question and I'll retrieve relevant passages before generating an answer.</p>
              {doc && (
                <div className="suggestions">
                  {["Summarize this document", "What are the key points?", "Explain the main topic"].map(s => (
                    <button key={s} onClick={() => setQuestion(s)}>
                      {s} <ArrowRight size={13} />
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {messages.map((m, i) => (
            <div className={`chat-message ${m.role}`} key={i}>
              <div className="chat-avatar">
                {m.role === "assistant" ? <Bot size={18} /> : <User size={17} />}
              </div>
              <div className="chat-message-body">
                <span className="message-author">{m.role === "assistant" ? "DOCUMIND AI" : "YOU"}</span>
                <div className="chat-bubble">{m.content || m.answer}</div>

                {m.sources?.length > 0 && (
                  <div className="source-panel">
                    <div className="source-heading"><BookOpen size={15} /> SOURCES ({m.sources.length})</div>
                    {m.sources.map((s, j) => (
                      <div className="source-item" key={s.chunk_id || j}>
                        <strong>{s.page ? `Page ${s.page}` : "Document excerpt"}</strong>
                        <p>{s.excerpt}</p>
                        <small>Cosine distance: {s.distance}</small>
                      </div>
                    ))}
                  </div>
                )}

                {m.grounded === false && (
                  <div className="grounded-warning"><ShieldCheck size={14} /> No sufficiently relevant passage was found.</div>
                )}

                {m.trace && (
                  <details className="trace-details">
                    <summary><Activity size={14} /> Retrieval trace</summary>
                    <ol>{m.trace.map((t, j) => <li key={j}>{t}</li>)}</ol>
                  </details>
                )}
              </div>
            </div>
          ))}

          {busy && (
            <div className="chat-message assistant">
              <div className="chat-avatar"><Bot size={18} /></div>
              <div className="chat-message-body">
                <span className="message-author">DOCUMIND AI</span>
                <div className="chat-bubble typing"><span></span><span></span><span></span> Searching your knowledge base...</div>
              </div>
            </div>
          )}
          <div ref={bottom} />
        </div>

        {!doc && <div className="chat-no-document">Upload a document before asking questions.</div>}

        <div className="chat-composer">
          <textarea
            value={question}
            onChange={e => setQuestion(e.target.value)}
            onKeyDown={e => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                send();
              }
            }}
            placeholder="Ask anything about your document..."
            disabled={!doc || busy}
          />
          <button disabled={!doc || busy || question.trim().length < 3} onClick={send}>
            {busy ? <LoaderCircle className="spin" /> : <Send size={18} />}
          </button>
          <small>Enter to send · Shift + Enter for a new line</small>
        </div>
      </div>
    );
  }

  function PipelinePanel() {
    const stages = [
      { n: "01", title: "Document ingestion", desc: "PDF/TXT parsing and text extraction", icon: FileUp, state: doc ? "Complete" : "Waiting" },
      { n: "02", title: "Text chunking", desc: "Split text into manageable passages", icon: GitBranch, state: doc ? "Complete" : "Waiting" },
      { n: "03", title: "Vector embeddings", desc: "Sentence Transformer embeddings", icon: BrainCircuit, state: doc ? "Indexed" : "Waiting" },
      { n: "04", title: "Vector storage", desc: "Persistent ChromaDB collection", icon: Database, state: doc ? "Ready" : "Waiting" },
      { n: "05", title: "Semantic retrieval", desc: "Find relevant top-K passages", icon: Search, state: "On query" },
      { n: "06", title: "Grounded generation", desc: `LLM: ${model}`, icon: Sparkles, state: online ? "Available" : "Offline" }
    ];

    return (
      <div className="panel-stack">
        <div className="section-heading">
          <span className="eyebrow">RETRIEVAL AUGMENTED GENERATION</span>
          <h2>Inside the RAG pipeline</h2>
          <p>Explore how a document becomes searchable knowledge and grounded answers.</p>
        </div>
        <div className="pipeline-banner">
          <div className="pipeline-banner-icon"><GitBranch size={24} /></div>
          <div><strong>Document-to-answer architecture</strong><span>Six stages · Single-document retrieval workflow</span></div>
          <span className="status-pill">{doc ? "Document indexed" : "Awaiting document"}</span>
        </div>
        <div className="pipeline-list">
          {stages.map((s, i) => {
            const Icon = s.icon;
            return (
              <React.Fragment key={s.n}>
                <div className="pipeline-stage">
                  <div className="stage-number">{s.n}</div>
                  <div className="stage-icon"><Icon size={20} /></div>
                  <div className="stage-copy"><strong>{s.title}</strong><span>{s.desc}</span></div>
                  <span className={`stage-status ${s.state === "Waiting" || s.state === "Offline" ? "muted" : ""}`}>{s.state}</span>
                </div>
                {i !== stages.length - 1 && <div className="pipeline-connector"><ChevronRight size={15} /></div>}
              </React.Fragment>
            );
          })}
        </div>
        <div className="info-note"><CircleHelp size={17} /><p>Retrieval happens when you ask a question. The system searches ChromaDB for relevant passages and sends them to the language model as context.</p></div>
      </div>
    );
  }

  function AgentPanel() {
    return (
      <div className="panel-stack">
        <div className="section-heading">
          <span className="eyebrow">SINGLE-AGENT SYSTEMS · N8N AUTOMATION</span>
          <h2>Agent & automation</h2>
          <p>A focused agent workflow with an optional webhook integration.</p>
        </div>
        <div className="agent-card">
          <div className="agent-card-top">
            <div className="agent-icon"><Bot size={27} /></div>
            <div><span className="eyebrow">AI AGENT</span><h3>DocuMind Retrieval Agent</h3><p>Single-agent document question-answering system</p></div>
            <span className="status-pill">{online ? "API available" : "Offline"}</span>
          </div>
          <div className="agent-flow">
            <div><MessageSquare size={19} /><strong>User query</strong><small>Question input</small></div>
            <ArrowRight size={17} />
            <div><Search size={19} /><strong>RAG tool</strong><small>Retrieve context</small></div>
            <ArrowRight size={17} />
            <div><BrainCircuit size={19} /><strong>LLM</strong><small>Generate answer</small></div>
          </div>
          <div className="agent-description"><ShieldCheck size={17} /><p>Answers are instructed to use retrieved document excerpts and avoid unsupported outside knowledge.</p></div>
        </div>
        <div className="automation-card">
          <div className="automation-title"><Workflow size={21} /><div><h3>n8n webhook integration</h3><p>External workflow trigger</p></div><span className="stage-status muted">Integration endpoint</span></div>
          <div className="webhook-code">POST /webhooks/n8n</div>
          <p className="automation-desc">The backend exposes a webhook endpoint that accepts a question payload and returns the document-grounded answer. Connect it to an n8n workflow to forward responses to Slack or Telegram.</p>
          <div className="integration-tags"><span>n8n</span><span>Webhook</span><span>Slack / Telegram</span></div>
          <div className="info-note"><CircleHelp size={16} /><p>Configure the n8n workflow and destination credentials separately. This page describes the integration; it does not claim an external workflow is already connected.</p></div>
        </div>
      </div>
    );
  }

  function Overview() {
    return (
      <>
        <div className="welcome-row">
          <div>
            <span className="eyebrow">YOUR PRIVATE DOCUMENT ASSISTANT</span>
            <h1>Knowledge, <i>unlocked.</i></h1>
            <p>Turn your documents into answers. Powered by retrieval-augmented generation.</p>
          </div>
          <div className="welcome-mark"><BrainCircuit size={39} /></div>
        </div>

        <div className="stats-grid">
          <StatCard icon={FileText} label="Active document" value={doc ? "01" : "00"} detail={doc ? "Indexed" : "No file"} color="purple" />
          <StatCard icon={Database} label="Indexed chunks" value={count} detail="Vector store" color="blue" />
          <StatCard icon={BrainCircuit} label="Language model" value={model} detail="Configured model" color="pink" />
          <StatCard icon={Activity} label="Backend status" value={online ? "Online" : "Offline"} detail={online ? "API connected" : "Check backend"} color="green" />
        </div>

        <div className="overview-grid">
          <div className="main-card">
            <div className="card-heading"><div><span className="eyebrow">GET STARTED</span><h2>Your knowledge base</h2></div><FileText size={21} /></div>
            {doc ? (
              <>
                <DocumentCard />
                <div className="quick-actions">
                  <button className="btn-primary" onClick={() => goTo("assistant")}><MessageSquare size={16} /> Ask your document</button>
                  <button className="btn-secondary" onClick={() => goTo("documents")}>Manage document <ArrowRight size={15} /></button>
                </div>
              </>
            ) : <UploadPanel />}
          </div>

          <div className="side-card">
            <div className="card-heading"><div><span className="eyebrow">SYSTEM HEALTH</span><h2>Services</h2></div><Activity size={20} /></div>
            {[
              ["Backend API", online ? "Connected" : "Unavailable", online],
              ["Vector database", count > 0 ? "Has vectors" : "Empty", count > 0],
              ["LLM provider", health?.llm_provider || "Not reported", online],
              ["Language model", model, online]
            ].map(([name, status, ok]) => (
              <div className="service-row" key={name}>
                <span><i className={ok ? "dot online" : "dot"} />{name}</span>
                <small>{status}</small>
              </div>
            ))}
            <button className="refresh-button" onClick={refresh}><Activity size={14} /> Refresh status</button>
          </div>
        </div>

        <div className="module-section">
          <div className="card-heading"><div><span className="eyebrow">PROJECT ARCHITECTURE</span><h2>Five learning modules, one solution.</h2></div></div>
          <div className="module-grid">
            {[
              [Sparkles, "01", "Prompt Engineering", "Grounded prompts and reliable answers"],
              [BrainCircuit, "02", "Python Engineering", "Document processing and retrieval"],
              [Workflow, "03", "n8n Automation", "Webhook-based workflow triggers"],
              [Database, "04", "RAG Architecture", "Chunking, embeddings and ChromaDB"],
              [Bot, "05", "Single-Agent Systems", "One focused retrieval tool and LLM"]
            ].map(([Icon, n, title, desc]) => (
              <div className="module-card" key={n}>
                <span className="module-icon"><Icon size={19} /></span>
                <small>MODULE {n}</small>
                <strong>{title}</strong>
                <p>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </>
    );
  }

  const titles = {
    overview: ["Overview", "Your document intelligence workspace"],
    documents: ["Documents", "Manage your single-document knowledge base"],
    assistant: ["AI Assistant", "Ask questions grounded in your document"],
    pipeline: ["RAG Pipeline", "Explore the retrieval and generation workflow"],
    agent: ["Agent & Automation", "Single-agent architecture and webhook integration"]
  };

  return (
    <div className="app-shell">
      <aside className={`app-sidebar ${menu ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-logo"><BrainCircuit size={23} /></div>
          <div><strong>documind<span>.</span></strong><small>DOCUMENT INTELLIGENCE</small></div>
          <button className="mobile-close" onClick={() => setMenu(false)}><X /></button>
        </div>

        <button className="new-chat-button" onClick={newChat}><Plus size={16} /> New conversation</button>

        {navItems.map((item, i) => {
          const Icon = item.icon;
          return (
            <React.Fragment key={item.id}>
              {item.group && <div className="nav-group">{item.group}</div>}
              <button className={`nav-item ${active === item.id ? "active" : ""}`} onClick={() => goTo(item.id)}>
                <Icon size={18} /><span>{item.label}</span>
                {item.id === "documents" && doc && <span className="nav-count">1</span>}
              </button>
            </React.Fragment>
          );
        })}

        <div className="sidebar-bottom">
          <div className="sidebar-document">
            <span className="mini-file"><FileText size={17} /></span>
            <div><strong>{doc?.filename || "No active document"}</strong><small>{doc ? `${doc.chunks} chunks indexed` : "Upload to get started"}</small></div>
          </div>
          <div className="sidebar-health"><i className={online ? "dot online" : "dot"} />{online ? "Backend connected" : "Backend unavailable"}</div>
          <div className="sidebar-footer"><ShieldCheck size={14} /> Evidence-grounded AI</div>
        </div>
      </aside>

      {menu && <button className="sidebar-overlay" onClick={() => setMenu(false)} aria-label="Close navigation" />}

      <main className="app-main">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu" onClick={() => setMenu(true)}><Menu /></button>
            <div><span>Workspace</span><ChevronRight size={14} /><strong>{titles[active][0]}</strong></div>
          </div>
          <div className="topbar-right">
            <span className="model-chip"><Sparkles size={14} /> {model}</span>
            <span className={`connection-chip ${online ? "connected" : ""}`}><i />{online ? "Connected" : "Offline"}</span>
          </div>
        </header>

        <section className="page-content">
          {error && <div className="error-banner">{error}<button onClick={() => setError("")}><X size={15} /></button></div>}

          {active !== "overview" && (
            <div className="page-heading">
              <div><span className="eyebrow">DOCUMIND WORKSPACE</span><h1>{titles[active][0]}</h1><p>{titles[active][1]}</p></div>
              {active === "documents" && <button className="btn-primary" onClick={() => fileRef.current?.click()}><Plus size={16} /> Upload document</button>}
            </div>
          )}

          {active === "overview" && <Overview />}

          {active === "documents" && (
            <div className="panel-stack">
              <div className="section-heading"><span className="eyebrow">KNOWLEDGE BASE</span><h2>Your document</h2><p>Manage the document used by your retrieval system.</p></div>
              {doc ? <DocumentCard /> : <UploadPanel />}
              <input ref={fileRef} type="file" accept=".pdf,.txt" hidden onChange={e => upload(e.target.files?.[0])} />
              <div className="info-note"><ShieldCheck size={17} /><p>This project is configured for a single active document. Uploading another document replaces the active document according to the backend's indexing logic.</p></div>
            </div>
          )}

          {active === "assistant" && (
            <div className="panel-stack">
              <div className="section-heading"><span className="eyebrow">DOCUMENT QUESTION ANSWERING</span><h2>Chat with your document</h2><p>Ask questions and inspect the retrieved evidence behind each answer.</p></div>
              <ChatPanel />
            </div>
          )}

          {active === "pipeline" && <PipelinePanel />}
          {active === "agent" && <AgentPanel />}

          <footer className="app-footer"><span>DOCUMIND · SINGLE-DOCUMENT RAG</span><span>Built for clarity, grounded in evidence.</span></footer>
        </section>
      </main>
    </div>
  );
}

import { useCallback, useEffect, useState } from "react";
import {
  Activity, AlertTriangle, ArrowUpRight, Bell, Check, ChevronRight,
  CircleHelp, Clock3, Cpu, Database, RefreshCw, Search, Send, ShieldCheck, Siren,
  Terminal, X,
} from "lucide-react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
const timeLabel = (value) => new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
const displayScore = (value) => `${Math.round(value * 100)}%`;

async function request(path, options) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

function App() {
  const [metrics, setMetrics] = useState(null);
  const [logs, setLogs] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [query, setQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState("all");
  const [activeSection, setActiveSection] = useState(() => window.location.hash === "#alert-history" ? "alert-history" : "overview");
  const [alertQuery, setAlertQuery] = useState("");
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(new Date());

  const refresh = useCallback(async () => {
    try {
      const [nextMetrics, nextLogs, nextAlerts, nextPatterns] = await Promise.all([
        request("/api/metrics"), request("/api/logs?limit=100"),
        request("/api/alerts?limit=500"), request("/api/patterns"),
      ]);
      setMetrics(nextMetrics);
      setLogs(nextLogs);
      setAlerts(nextAlerts);
      setPatterns(nextPatterns);
      setLastUpdated(new Date());
      setError("");
    } catch (reason) {
      setError(`API unavailable: ${reason.message}`);
    }
  }, []);

  const navigateTo = (section) => {
    setActiveSection(section);
    window.history.replaceState(null, "", `#${section}`);
    if (section === "alert-history") {
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    window.requestAnimationFrame(() => {
      document.getElementById(section)?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  };

  useEffect(() => {
    refresh();
    const timer = window.setInterval(refresh, 5000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const submitLogs = async (event) => {
    event.preventDefault();
    const lines = input.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
    if (!lines.length) return;
    setBusy(true);
    try {
      await request("/api/logs", { method: "POST", body: JSON.stringify({ lines }) });
      setInput("");
      await refresh();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setBusy(false);
    }
  };

  const filteredLogs = logs.filter((log) => {
    const matchesText = `${log.message} ${log.level} ${log.template}`.toLowerCase().includes(query.toLowerCase());
    const matchesType = activeFilter === "all" || (activeFilter === "anomaly" ? log.is_anomaly : !log.is_anomaly);
    return matchesText && matchesType;
  });
  const filteredAlerts = alerts.filter((alert) =>
    `${alert.message} ${alert.severity} ${alert.template}`.toLowerCase().includes(alertQuery.toLowerCase())
  );
  const anomalyRate = metrics ? metrics.anomaly_rate * 100 : 0;
  const pageTitle = activeSection === "alert-history" ? "Alert history" : "Overview";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Activity size={18} /></div><div><b>sentinel</b><span>LOG INTELLIGENCE</span></div></div>
        <div className="workspace"><span className="workspace-dot" /> Local workspace <ChevronRight size={14} /></div>
        <div className="nav-caption">MONITORING</div>
        <nav>
          <a href="#overview" className={`nav-link ${activeSection === "overview" ? "selected" : ""}`} onClick={(event) => { event.preventDefault(); navigateTo("overview"); }}><Activity size={17} /> Overview <span className="nav-count">01</span></a>
          <a href="#log-explorer" className={`nav-link ${activeSection === "log-explorer" ? "selected" : ""}`} onClick={(event) => { event.preventDefault(); navigateTo("log-explorer"); }}><Terminal size={17} /> Log explorer</a>
          <a href="#failure-patterns" className={`nav-link ${activeSection === "failure-patterns" ? "selected" : ""}`} onClick={(event) => { event.preventDefault(); navigateTo("failure-patterns"); }}><Siren size={17} /> Failure patterns <span className="nav-count">{patterns.length}</span></a>
          <a href="#alert-history" className={`nav-link ${activeSection === "alert-history" ? "selected" : ""}`} onClick={(event) => { event.preventDefault(); navigateTo("alert-history"); }}><Bell size={17} /> Alert history <span className="nav-count">{alerts.length}</span></a>
        </nav>
        <div className="nav-caption model-caption">INTELLIGENCE</div>
        <div className="model-card">
          <div className="model-icon"><Cpu size={15} /></div>
          <div className="model-copy"><b>Isolation Forest</b><span>Unsupervised · Active</span></div>
          <span className="live-dot" />
          <div className="model-foot"><span>SEQUENCE MODEL</span><b>LSTM autoencoder</b><small>Available for offline training</small></div>
        </div>
        <div className="sidebar-bottom">
          <div className="system-status"><span className="live-dot" /><span>All systems operational</span></div>
          <div className="user-row"><div className="avatar">SA</div><div><b>System Admin</b><span>Local workspace</span></div><CircleHelp size={17} /></div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumbs">Monitoring <span>/</span> <b>{pageTitle}</b></div>
          <div className="top-actions"><span className="updated"><span className="live-dot" /> Live · updated {timeLabel(lastUpdated)}</span><button className="icon-button" onClick={refresh} title="Refresh"><RefreshCw size={16} /></button><div className="top-avatar">SA</div></div>
        </header>
        <div className="page-content">
          {error && <div className="error-banner"><AlertTriangle size={16} />{error}<button onClick={() => setError("")}><X size={15} /></button></div>}
          {activeSection === "alert-history" ? (
            <section className="alert-history-page" id="alert-history">
              <div className="page-heading">
                <div><div className="eyebrow"><span className="eyebrow-line" /> INVESTIGATION</div><h1>Alert history<span className="heading-period">.</span></h1><p>Recent anomaly alerts from this session (up to 500).</p></div>
                <span className="subtle-count">{alerts.length} ALERTS</span>
              </div>
              <div className="panel alert-history-panel">
                <div className="panel-head log-head">
                  <div><div className="panel-title">Detected alerts</div><div className="panel-subtitle">{filteredAlerts.length} matching alerts · newest first</div></div>
                  <div className="search-box"><Search size={15} /><input value={alertQuery} onChange={(event) => setAlertQuery(event.target.value)} placeholder="Search alerts..." /></div>
                </div>
                <div className="alert-history-table" style={{ overflowX: "auto" }}>
                  <div className="table-row table-header" style={{ display: "grid", gridTemplateColumns: "150px 90px minmax(220px, 1.5fr) minmax(180px, 1fr) 55px", gap: 12, minWidth: 760 }}><span>TIME</span><span>SEVERITY</span><span>MESSAGE</span><span>TEMPLATE</span><span>SCORE</span></div>
                  {filteredAlerts.map((alert) => <div className="table-row" key={alert.id} style={{ display: "grid", gridTemplateColumns: "150px 90px minmax(220px, 1.5fr) minmax(180px, 1fr) 55px", gap: 12, alignItems: "center", minWidth: 760 }}><span className="log-time">{new Date(alert.timestamp).toLocaleString()}</span><span><SeverityTag level={alert.severity} /></span><span style={{ overflowWrap: "anywhere", color: "#c0c7d3", fontSize: 10 }}>{alert.message}</span><code style={{ overflowWrap: "anywhere", color: "#8f9aaa", fontSize: 9 }}>{alert.template}</code><span className="history-score">{displayScore(alert.anomaly_score)}</span></div>)}
                  {!filteredAlerts.length && <EmptyState icon={<Bell size={18} />} title={alerts.length ? "No matching alerts" : "No alerts yet"} detail={alerts.length ? "Try a different search." : "Anomaly alerts will appear here when submitted logs are flagged."} />}
                </div>
              </div>
            </section>
          ) : (
          <>
          <section className="page-heading" id="overview">
            <div><div className="eyebrow"><span className="eyebrow-line" /> SYSTEM HEALTH</div><h1>Log overview<span className="heading-period">.</span></h1><p>Real-time visibility into your infrastructure signals.</p></div>
            <div className="heading-actions"><button className="button primary" onClick={() => document.getElementById("log-explorer")?.scrollIntoView({ behavior: "smooth" })}><Terminal size={15} /> Enter logs</button></div>
          </section>

          <section className="metric-grid">
            <MetricCard label="Total log events" value={metrics?.total_logs ?? "—"} note="Processed this session" icon={<Database size={16} />} tone="blue" trend="Streaming" />
            <MetricCard label="Anomalies detected" value={metrics?.anomaly_count ?? "—"} note="Flagged for investigation" icon={<AlertTriangle size={16} />} tone="amber" trend={metrics?.anomaly_count ? "Needs attention" : "All clear"} />
            <MetricCard label="Anomaly rate" value={metrics ? `${anomalyRate.toFixed(1)}%` : "—"} note="Of all processed events" icon={<Activity size={16} />} tone="violet" trend={anomalyRate > 10 ? "Elevated" : "Within range"} />
            <MetricCard label="Avg. detection latency" value={metrics ? `${metrics.average_latency_ms.toFixed(2)} ms` : "—"} note="Per event · model inference" icon={<Clock3 size={16} />} tone="green" trend="Low latency" />
          </section>

          <section className="primary-grid">
            <div className="panel activity-panel">
              <div className="panel-head"><div><div className="panel-title">Event activity</div><div className="panel-subtitle">Log volume and anomaly signal</div></div><div className="legend"><span><i className="legend-normal" /> Normal</span><span><i className="legend-alert" /> Anomaly</span></div></div>
              <ActivityChart logs={logs} />
              <div className="chart-foot"><span><span className="live-dot" /> Live ingestion</span><span>Polling every 5 seconds</span></div>
            </div>
            <div className="panel alert-panel">
              <div className="panel-head"><div><div className="panel-title">Recent alerts</div><div className="panel-subtitle">Anomalies requiring attention</div></div><span className="alert-count">{alerts.length.toString().padStart(2, "0")}</span></div>
              <div className="alert-list">
                {alerts.slice(0, 4).map((alert) => <div className="alert-item" key={alert.id}><div className={`alert-symbol ${alert.severity.toLowerCase()}`}><AlertTriangle size={15} /></div><div className="alert-info"><div className="alert-name">{alert.severity} event detected</div><div className="alert-message">{alert.message}</div><div className="alert-meta">{timeLabel(alert.timestamp)} <span>·</span> Score {displayScore(alert.anomaly_score)}</div></div><ChevronRight size={15} className="alert-chevron" /></div>)}
                {!alerts.length && <EmptyState icon={<ShieldCheck size={18} />} title="No active alerts" detail="New anomalies appear here as logs arrive." />}
              </div>
              <button className="text-button" onClick={() => navigateTo("alert-history")}>View alert history <ArrowUpRight size={14} /></button>
            </div>
          </section>

          <section className="panel patterns-panel" id="failure-patterns">
            <div className="panel-head"><div><div className="panel-title">Failure patterns</div><div className="panel-subtitle">Recurring anomaly templates grouped automatically</div></div><span className="subtle-count">{patterns.length} PATTERNS</span></div>
            {patterns.length ? <div className="pattern-table">
              <div className="table-row table-header pattern-cols"><span>LOG TEMPLATE</span><span>SEVERITY</span><span>OCCURRENCES</span><span>LAST SEEN</span></div>
              {patterns.slice(0, 4).map((pattern) => <div className="table-row pattern-cols" key={pattern.template}><span className="template-cell"><code>{pattern.template}</code><small>{pattern.sample}</small></span><span><SeverityTag level={pattern.severity} /></span><span className="occurrences">{pattern.count} <span>events</span></span><span className="last-seen">{timeLabel(pattern.last_seen)}</span></div>)}
            </div> : <EmptyState icon={<Check size={18} />} title="No recurring failures" detail="Anomaly templates will be grouped here as patterns emerge." />}
          </section>

          <section className="panel log-panel" id="log-explorer">
            <div className="panel-head log-head"><div><div className="panel-title">Live log stream</div><div className="panel-subtitle">{filteredLogs.length} events · most recent first</div></div><div className="log-tools"><div className="search-box"><Search size={15} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search events..." /></div><div className="filter-tabs"><button className={activeFilter === "all" ? "active" : ""} onClick={() => setActiveFilter("all")}>All</button><button className={activeFilter === "anomaly" ? "active" : ""} onClick={() => setActiveFilter("anomaly")}>Anomalies</button></div></div></div>
            <div className="log-table">
              <div className="table-row table-header log-cols"><span>TIME</span><span>LEVEL</span><span>MESSAGE</span><span>ANOMALY SCORE</span></div>
              {filteredLogs.slice(0, 8).map((log) => <div className={`table-row log-cols ${log.is_anomaly ? "row-anomaly" : ""}`} key={log.id}><span className="log-time">{timeLabel(log.timestamp)}</span><span><SeverityTag level={log.level} /></span><span className="log-message"><code>{log.message}</code>{log.is_anomaly && <span className="anomaly-chip"><AlertTriangle size={11} /> ANOMALY</span>}</span><span className="score-cell"><div className="score-track"><i style={{ width: `${Math.min(log.anomaly_score * 100, 100)}%` }} className={log.is_anomaly ? "score-high" : ""} /></div><b className={log.is_anomaly ? "score-text-high" : ""}>{displayScore(log.anomaly_score)}</b></span></div>)}
              {!filteredLogs.length && <EmptyState icon={<Search size={18} />} title="No matching events" detail="Try changing your search or filter." />}
            </div>
            <form className="ingest-form" onSubmit={submitLogs}><div className="ingest-icon"><Terminal size={16} /></div><textarea value={input} onChange={(event) => setInput(event.target.value)} placeholder="Paste log lines to analyze (one per line)..." rows="1" /><button className="button primary" disabled={busy || !input.trim()}><Send size={14} /> Analyze logs</button></form>
          </section>
          <footer className="footer"><span>Sentinel Log Intelligence <b>v1.0</b></span><span><span className="live-dot" /> Detector operational <span className="footer-divider">·</span> Isolation Forest</span></footer>
          </>
          )}
        </div>
      </main>
    </div>
  );
}

function MetricCard({ label, value, note, icon, tone, trend }) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><div className={`metric-icon ${tone}`}>{icon}</div></div><div className="metric-value">{value}</div><div className="metric-bottom"><span>{note}</span><span className={`metric-trend ${tone}`}>{trend}</span></div></article>;
}

function SeverityTag({ level }) {
  return <span className={`severity-tag ${level.toLowerCase()}`}><i />{level}</span>;
}

function EmptyState({ icon, title, detail }) {
  return <div className="empty-state"><div>{icon}</div><b>{title}</b><span>{detail}</span></div>;
}

function ActivityChart({ logs }) {
  const buckets = Array.from({ length: 24 }, (_, index) => ({ hour: index, normal: 0, anomaly: 0 }));
  logs.forEach((log) => {
    const hour = new Date(log.timestamp).getHours();
    buckets[hour][log.is_anomaly ? "anomaly" : "normal"] += 1;
  });
  const maximum = Math.max(2, ...buckets.map((bucket) => bucket.normal + bucket.anomaly));
  return <div className="chart-wrap"><div className="chart-y-labels"><span>{maximum}</span><span>{Math.round(maximum / 2)}</span><span>0</span></div><div className="chart">
    <div className="chart-grid"><i /><i /><i /></div>
    <div className="bars">{buckets.map((bucket) => {
      const normalHeight = Math.max(bucket.normal ? 4 : 0, (bucket.normal / maximum) * 100);
      const anomalyHeight = Math.max(bucket.anomaly ? 4 : 0, (bucket.anomaly / maximum) * 100);
      return <div className="bar-slot" key={bucket.hour} title={`${bucket.hour}:00 — ${bucket.normal} normal, ${bucket.anomaly} anomaly`}><div className="bar-stack"><i className="bar-anomaly" style={{ height: `${anomalyHeight}%` }} /><i className="bar-normal" style={{ height: `${normalHeight}%` }} /></div></div>;
    })}</div>
    <div className="chart-x-labels"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>Now</span></div>
  </div></div>;
}

export default App;

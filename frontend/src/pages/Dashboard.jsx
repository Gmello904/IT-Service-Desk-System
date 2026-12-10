import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";

const PRIORITY_COLORS = { critical: "#dc2626", high: "#ea580c", medium: "#ca8a04", low: "#16a34a" };

function Stat({ label, value, tone, to, hint }) {
  const body = (
    <div className={`stat ${tone || ""}`}>
      <div className="stat-value">{value ?? "—"}</div>
      <div className="stat-label">{label}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
  return to ? <Link to={to} className="stat-link">{body}</Link> : body;
}

function TrendChart({ data }) {
  const max = Math.max(1, ...data.flatMap((d) => [d.created, d.resolved]));
  const W = 560, H = 160, pad = 24;
  const step = (W - pad * 2) / data.length;
  const bw = Math.min(10, step / 2.6);
  const y = (v) => H - pad - (v / max) * (H - pad * 2);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Tickets created and resolved per day">
      {[0, 0.5, 1].map((f) => (
        <g key={f}>
          <line x1={pad} x2={W - pad} y1={y(max * f)} y2={y(max * f)} className="grid" />
          <text x={pad - 6} y={y(max * f) + 4} textAnchor="end" className="axis">{Math.round(max * f)}</text>
        </g>
      ))}
      {data.map((d, i) => {
        const x = pad + i * step + step / 2;
        return (
          <g key={d.date}>
            <rect x={x - bw - 1} y={y(d.created)} width={bw} height={H - pad - y(d.created)} fill="#2563eb" rx="2"><title>{`${d.date}: ${d.created} created`}</title></rect>
            <rect x={x + 1} y={y(d.resolved)} width={bw} height={H - pad - y(d.resolved)} fill="#16a34a" rx="2"><title>{`${d.date}: ${d.resolved} resolved`}</title></rect>
            {i % 2 === 0 && <text x={x} y={H - 8} textAnchor="middle" className="axis">{d.date.slice(8)}</text>}
          </g>
        );
      })}
    </svg>
  );
}

export default function Dashboard() {
  const [s, setS] = useState(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api.stats().then(setS).catch((e) => setErr(e.message));
  }, []);

  if (err) return <div className="alert">{err}</div>;
  if (!s) return <div className="muted">Loading…</div>;

  const t = s.totals;
  const totalPrio = Object.values(s.by_priority).reduce((a, b) => a + b, 0) || 1;

  return (
    <>
      <header className="page-head">
        <h1>Support performance</h1>
        <Link className="btn btn-primary" to="/tickets/new">+ New ticket</Link>
      </header>

      <section className="stats">
        <Stat label="Open" value={t.open} to="/tickets?status=open" />
        <Stat label="Pending" value={t.pending} to="/tickets?status=pending" />
        <Stat label="Resolved" value={t.resolved} to="/tickets?status=resolved" />
        <Stat label="Overdue" value={t.overdue} tone={t.overdue ? "bad" : ""} to="/tickets?overdue=true" />
        <Stat label="Unassigned" value={t.unassigned} tone={t.unassigned ? "warn" : ""} to="/tickets?unassigned=true" />
      </section>

      <section className="stats">
        <Stat label="SLA compliance" value={s.sla_compliance_pct != null ? `${s.sla_compliance_pct}%` : "—"} hint="resolved within deadline" />
        <Stat label="Avg first response" value={s.avg_first_response_hours != null ? `${s.avg_first_response_hours}h` : "—"} />
        <Stat label="Avg resolution" value={s.avg_resolution_hours != null ? `${s.avg_resolution_hours}h` : "—"} />
      </section>

      <div className="grid-2">
        <section className="card">
          <h2>Last 14 days</h2>
          <div className="legend"><span><i style={{ background: "#2563eb" }} /> Created</span><span><i style={{ background: "#16a34a" }} /> Resolved</span></div>
          <TrendChart data={s.trend} />
        </section>

        <section className="card">
          <h2>Active tickets by priority</h2>
          {Object.entries(s.by_priority).reverse().map(([p, n]) => (
            <div className="bar-row" key={p}>
              <span className="bar-label">{p}</span>
              <div className="bar-track"><div className="bar-fill" style={{ width: `${(n / totalPrio) * 100}%`, background: PRIORITY_COLORS[p] }} /></div>
              <span className="bar-num">{n}</span>
            </div>
          ))}
        </section>
      </div>

      <section className="card">
        <h2>Technician workload</h2>
        <table>
          <thead><tr><th>Technician</th><th>Open</th><th>Pending</th><th>Resolved</th></tr></thead>
          <tbody>
            {s.workload.map((w) => (
              <tr key={w.id}><td>{w.name}</td><td>{w.open}</td><td>{w.pending}</td><td>{w.resolved}</td></tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}

import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { PriorityBadge, StatusBadge, fmtDate, timeLeft } from "../util";

export default function Tickets() {
  const { isStaff } = useAuth();
  const [sp, setSp] = useSearchParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [q, setQ] = useState(sp.get("q") || "");

  const filters = {
    status: sp.get("status") || "",
    priority: sp.get("priority") || "",
    overdue: sp.get("overdue") || "",
    unassigned: sp.get("unassigned") || "",
    mine: sp.get("mine") || "",
    q: sp.get("q") || "",
    page: Number(sp.get("page") || 1),
  };

  useEffect(() => {
    setData(null);
    api.tickets({ ...filters, page_size: 15 }).then(setData).catch((e) => setErr(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sp]);

  const set = (key, value) => {
    const next = new URLSearchParams(sp);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setSp(next);
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <>
      <header className="page-head">
        <h1>{isStaff ? "Tickets" : "My tickets"}</h1>
        <Link className="btn btn-primary" to="/tickets/new">+ New ticket</Link>
      </header>

      <div className="filters card">
        <form onSubmit={(e) => { e.preventDefault(); set("q", q); }}>
          <input placeholder="Search title or description…" value={q} onChange={(e) => setQ(e.target.value)} />
        </form>
        <select value={filters.status} onChange={(e) => set("status", e.target.value)}>
          <option value="">All statuses</option>
          <option value="open">Open</option>
          <option value="pending">Pending</option>
          <option value="resolved">Resolved</option>
        </select>
        <select value={filters.priority} onChange={(e) => set("priority", e.target.value)}>
          <option value="">All priorities</option>
          {["critical", "high", "medium", "low"].map((p) => <option key={p} value={p}>{p}</option>)}
        </select>
        {isStaff && (
          <>
            <label className="check"><input type="checkbox" checked={!!filters.mine} onChange={(e) => set("mine", e.target.checked ? "true" : "")} /> Assigned to me</label>
            <label className="check"><input type="checkbox" checked={!!filters.unassigned} onChange={(e) => set("unassigned", e.target.checked ? "true" : "")} /> Unassigned</label>
            <label className="check"><input type="checkbox" checked={!!filters.overdue} onChange={(e) => set("overdue", e.target.checked ? "true" : "")} /> Overdue</label>
          </>
        )}
      </div>

      {err && <div className="alert">{err}</div>}
      <div className="card table-wrap">
        <table>
          <thead>
            <tr><th>#</th><th>Title</th><th>Status</th><th>Priority</th><th>Requester</th><th>Assignee</th><th>Resolution SLA</th><th>Created</th></tr>
          </thead>
          <tbody>
            {!data && <tr><td colSpan="8" className="muted">Loading…</td></tr>}
            {data?.items.length === 0 && <tr><td colSpan="8" className="muted">No tickets match.</td></tr>}
            {data?.items.map((t) => {
              const sla = t.status === "resolved" ? null : timeLeft(t.resolution_due);
              return (
                <tr key={t.id}>
                  <td>{t.id}</td>
                  <td><Link to={`/tickets/${t.id}`}>{t.title}</Link><div className="muted small">{t.category}</div></td>
                  <td><StatusBadge value={t.status} /></td>
                  <td><PriorityBadge value={t.priority} /></td>
                  <td>{t.requester.full_name}</td>
                  <td>{t.assignee?.full_name || <span className="muted">Unassigned</span>}</td>
                  <td>{sla ? <span className={sla.late ? "late" : "ok"}>{sla.text}</span> : <span className={t.resolution_breached ? "late" : "ok"}>{t.resolution_breached ? "Missed" : "Met"}</span>}</td>
                  <td className="nowrap">{fmtDate(t.created_at)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {data && data.total > data.page_size && (
        <div className="pager">
          <button className="btn" disabled={filters.page <= 1} onClick={() => set("page", filters.page - 1)}>← Prev</button>
          <span className="muted">Page {filters.page} of {pages} · {data.total} tickets</span>
          <button className="btn" disabled={filters.page >= pages} onClick={() => set("page", filters.page + 1)}>Next →</button>
        </div>
      )}
    </>
  );
}

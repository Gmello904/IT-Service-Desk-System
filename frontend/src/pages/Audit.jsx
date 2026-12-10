import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { fmtDate } from "../util";

const ACTIONS = ["login", "ticket_created", "ticket_updated", "comment_added", "user_created", "user_updated"];

function Details({ raw }) {
  if (!raw) return <span className="muted">—</span>;
  let obj;
  try { obj = JSON.parse(raw); } catch { return <code>{raw}</code>; }
  return (
    <div className="small">
      {Object.entries(obj).map(([k, v]) => (
        <div key={k}>
          <strong>{k}</strong>:{" "}
          {v && typeof v === "object" && "from" in v ? <>{String(v.from ?? "—")} → {String(v.to ?? "—")}</> : String(v)}
        </div>
      ))}
    </div>
  );
}

export default function Audit() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [action, setAction] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    setData(null);
    api.audit({ action, page, page_size: 25 }).then(setData).catch((e) => setErr(e.message));
  }, [action, page]);

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <>
      <header className="page-head"><h1>Audit log</h1></header>
      <div className="filters card">
        <select value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }}>
          <option value="">All actions</option>
          {ACTIONS.map((a) => <option key={a} value={a}>{a}</option>)}
        </select>
      </div>
      {err && <div className="alert">{err}</div>}
      <div className="card table-wrap">
        <table>
          <thead><tr><th>When</th><th>User</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead>
          <tbody>
            {!data && <tr><td colSpan="5" className="muted">Loading…</td></tr>}
            {data?.items.map((a) => (
              <tr key={a.id}>
                <td className="nowrap">{fmtDate(a.created_at)}</td>
                <td>{a.user?.full_name || <span className="muted">system</span>}</td>
                <td><code>{a.action}</code></td>
                <td>{a.entity_type === "ticket" && a.entity_id ? <Link to={`/tickets/${a.entity_id}`}>ticket #{a.entity_id}</Link> : `${a.entity_type}${a.entity_id ? ` #${a.entity_id}` : ""}`}</td>
                <td><Details raw={a.details} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {data && data.total > data.page_size && (
        <div className="pager">
          <button className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>← Prev</button>
          <span className="muted">Page {page} of {pages}</span>
          <button className="btn" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next →</button>
        </div>
      )}
    </>
  );
}

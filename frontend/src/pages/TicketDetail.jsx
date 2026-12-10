import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { PriorityBadge, StatusBadge, fmtDate, timeLeft } from "../util";

function SlaLine({ label, due, doneAt }) {
  const r = timeLeft(due, doneAt);
  return (
    <div className="kv">
      <span className="muted">{label}</span>
      <span>
        {fmtDate(due)}{" "}
        <span className={r.late ? "late" : "ok"}>
          {doneAt ? (r.late ? "· missed" : "· met") : `· ${r.text}`}
        </span>
      </span>
    </div>
  );
}

export default function TicketDetail() {
  const { id } = useParams();
  const { isStaff } = useAuth();
  const [t, setT] = useState(null);
  const [techs, setTechs] = useState([]);
  const [err, setErr] = useState("");
  const [body, setBody] = useState("");
  const [internal, setInternal] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => api.ticket(id).then(setT).catch((e) => setErr(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (isStaff) api.technicians().then(setTechs).catch(() => {}); }, [isStaff]);

  const update = async (patch) => {
    setErr("");
    try { setT(await api.updateTicket(id, patch)); } catch (e) { setErr(e.message); }
  };

  const comment = async (e) => {
    e.preventDefault();
    if (!body.trim()) return;
    setBusy(true);
    try {
      await api.addComment(id, { body, is_internal: internal });
      setBody("");
      setInternal(false);
      await load();
    } catch (ex) { setErr(ex.message); }
    setBusy(false);
  };

  if (err && !t) return <div className="alert">{err}</div>;
  if (!t) return <div className="muted">Loading…</div>;

  return (
    <>
      <header className="page-head">
        <div>
          <Link to="/tickets" className="muted small">← All tickets</Link>
          <h1>#{t.id} · {t.title}</h1>
        </div>
        <div className="badges"><StatusBadge value={t.status} /><PriorityBadge value={t.priority} /></div>
      </header>
      {err && <div className="alert">{err}</div>}

      <div className="detail">
        <div>
          <section className="card">
            <h2>Description</h2>
            <p className="prewrap">{t.description}</p>
          </section>

          <section className="card">
            <h2>Conversation</h2>
            {t.comments.length === 0 && <p className="muted">No replies yet.</p>}
            {t.comments.map((c) => (
              <div key={c.id} className={`comment ${c.is_internal ? "internal" : ""}`}>
                <div className="comment-head">
                  <strong>{c.author.full_name}</strong>
                  <span className="muted small">{c.author.role} · {fmtDate(c.created_at)}</span>
                  {c.is_internal && <span className="badge badge-internal">internal note</span>}
                </div>
                <p className="prewrap">{c.body}</p>
              </div>
            ))}
            <form onSubmit={comment} className="form">
              <textarea rows="3" placeholder="Write a reply…" value={body} onChange={(e) => setBody(e.target.value)} />
              <div className="row space">
                {isStaff ? <label className="check"><input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} /> Internal note (hidden from requester)</label> : <span />}
                <button className="btn btn-primary" disabled={busy || !body.trim()}>Send</button>
              </div>
            </form>
          </section>
        </div>

        <aside>
          <section className="card">
            <h2>Details</h2>
            <div className="kv"><span className="muted">Requester</span><span>{t.requester.full_name}</span></div>
            <div className="kv"><span className="muted">Category</span><span>{t.category}</span></div>
            <div className="kv"><span className="muted">Created</span><span>{fmtDate(t.created_at)}</span></div>
            <div className="kv"><span className="muted">Updated</span><span>{fmtDate(t.updated_at)}</span></div>
            <SlaLine label="First response" due={t.first_response_due} doneAt={t.first_responded_at} />
            <SlaLine label="Resolution" due={t.resolution_due} doneAt={t.resolved_at} />
          </section>

          {isStaff ? (
            <section className="card form">
              <h2>Manage</h2>
              <label>Status
                <select value={t.status} onChange={(e) => update({ status: e.target.value })}>
                  <option value="open">Open</option><option value="pending">Pending</option><option value="resolved">Resolved</option>
                </select>
              </label>
              <label>Priority
                <select value={t.priority} onChange={(e) => update({ priority: e.target.value })}>
                  {["critical", "high", "medium", "low"].map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </label>
              <label>Assignee
                <select value={t.assignee?.id ?? ""} onChange={(e) => (e.target.value ? update({ assignee_id: Number(e.target.value) }) : update({ unassign: true }))}>
                  <option value="">Unassigned</option>
                  {techs.map((u) => <option key={u.id} value={u.id}>{u.full_name}</option>)}
                </select>
              </label>
            </section>
          ) : (
            <section className="card">
              <div className="kv"><span className="muted">Assignee</span><span>{t.assignee?.full_name || "Not yet assigned"}</span></div>
            </section>
          )}
        </aside>
      </div>
    </>
  );
}

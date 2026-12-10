import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { CATEGORIES } from "../util";

const SLA = { critical: "respond in 1h, resolve in 4h", high: "respond in 4h, resolve in 8h", medium: "respond in 8h, resolve in 24h", low: "respond in 24h, resolve in 72h" };

export default function TicketNew() {
  const nav = useNavigate();
  const [form, setForm] = useState({ title: "", description: "", category: "General", priority: "medium" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      const t = await api.createTicket(form);
      nav(`/tickets/${t.id}`);
    } catch (ex) {
      setErr(ex.message);
      setBusy(false);
    }
  };

  return (
    <>
      <header className="page-head"><h1>New ticket</h1></header>
      <form className="card form" onSubmit={submit}>
        <label>Title<input value={form.title} onChange={set("title")} minLength={3} maxLength={200} required placeholder="Short summary of the problem" /></label>
        <label>Description<textarea rows="6" value={form.description} onChange={set("description")} required placeholder="What happened? What have you tried?" /></label>
        <div className="row">
          <label>Category
            <select value={form.category} onChange={set("category")}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select>
          </label>
          <label>Priority
            <select value={form.priority} onChange={set("priority")}>{Object.keys(SLA).reverse().map((p) => <option key={p} value={p}>{p}</option>)}</select>
          </label>
        </div>
        <p className="muted small">Target: {SLA[form.priority]}.</p>
        {err && <div className="alert">{err}</div>}
        <div><button className="btn btn-primary" disabled={busy}>{busy ? "Submitting…" : "Submit ticket"}</button></div>
      </form>
    </>
  );
}

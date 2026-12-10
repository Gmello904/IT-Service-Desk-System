import { useEffect, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { Badge, fmtDate } from "../util";

const EMPTY = { full_name: "", email: "", password: "", role: "employee", department: "" };

export default function Users() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState(null);
  const [form, setForm] = useState(EMPTY);
  const [err, setErr] = useState("");
  const [show, setShow] = useState(false);

  const load = () => api.users().then(setUsers).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const create = async (e) => {
    e.preventDefault();
    setErr("");
    try {
      await api.createUser({ ...form, department: form.department || null });
      setForm(EMPTY);
      setShow(false);
      load();
    } catch (ex) { setErr(ex.message); }
  };

  const patch = async (id, body) => {
    setErr("");
    try { await api.updateUser(id, body); load(); } catch (ex) { setErr(ex.message); }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <>
      <header className="page-head">
        <h1>Employees &amp; technicians</h1>
        <button className="btn btn-primary" onClick={() => setShow(!show)}>{show ? "Cancel" : "+ Add user"}</button>
      </header>
      {err && <div className="alert">{err}</div>}

      {show && (
        <form className="card form" onSubmit={create}>
          <div className="row">
            <label>Full name<input value={form.full_name} onChange={set("full_name")} required /></label>
            <label>Email<input type="email" value={form.email} onChange={set("email")} required /></label>
          </div>
          <div className="row">
            <label>Temporary password<input type="password" minLength={6} value={form.password} onChange={set("password")} required /></label>
            <label>Department<input value={form.department} onChange={set("department")} /></label>
            <label>Role
              <select value={form.role} onChange={set("role")}>
                <option value="employee">Employee</option><option value="technician">Technician</option><option value="admin">Admin</option>
              </select>
            </label>
          </div>
          <div><button className="btn btn-primary">Create user</button></div>
        </form>
      )}

      <div className="card table-wrap">
        <table>
          <thead><tr><th>Name</th><th>Email</th><th>Department</th><th>Role</th><th>Status</th><th>Joined</th><th /></tr></thead>
          <tbody>
            {!users && <tr><td colSpan="7" className="muted">Loading…</td></tr>}
            {users?.map((u) => (
              <tr key={u.id} className={u.is_active ? "" : "inactive"}>
                <td>{u.full_name}</td>
                <td>{u.email}</td>
                <td>{u.department || "—"}</td>
                <td>
                  <select value={u.role} disabled={u.id === me.id} onChange={(e) => patch(u.id, { role: e.target.value })}>
                    <option value="employee">employee</option><option value="technician">technician</option><option value="admin">admin</option>
                  </select>
                </td>
                <td><Badge kind={u.is_active ? "resolved" : "p-critical"}>{u.is_active ? "active" : "disabled"}</Badge></td>
                <td className="nowrap">{fmtDate(u.created_at)}</td>
                <td>
                  {u.id !== me.id && (
                    <button className="btn btn-ghost" onClick={() => patch(u.id, { is_active: !u.is_active })}>
                      {u.is_active ? "Deactivate" : "Reactivate"}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

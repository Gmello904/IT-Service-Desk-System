import { Navigate, NavLink, Outlet, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Tickets from "./pages/Tickets";
import TicketNew from "./pages/TicketNew";
import TicketDetail from "./pages/TicketDetail";
import Users from "./pages/Users";
import Audit from "./pages/Audit";

function Layout() {
  const { user, logout, isStaff } = useAuth();
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">◆</span> Service Desk
        </div>
        <nav>
          {isStaff && <NavLink to="/">Dashboard</NavLink>}
          <NavLink to="/tickets" end={false}>
            {isStaff ? "Tickets" : "My tickets"}
          </NavLink>
          <NavLink to="/tickets/new">New ticket</NavLink>
          {user.role === "admin" && <NavLink to="/users">Users</NavLink>}
          {user.role === "admin" && <NavLink to="/audit">Audit log</NavLink>}
        </nav>
        <div className="sidebar-foot">
          <div className="who">
            <strong>{user.full_name}</strong>
            <span className="muted">{user.role}</span>
          </div>
          <button className="btn btn-ghost" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}

function Protected({ roles }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="center muted">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/tickets" replace />;
  return <Layout />;
}

function Home() {
  const { isStaff } = useAuth();
  return isStaff ? <Dashboard /> : <Navigate to="/tickets" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected />}>
        <Route path="/" element={<Home />} />
        <Route path="/tickets" element={<Tickets />} />
        <Route path="/tickets/new" element={<TicketNew />} />
        <Route path="/tickets/:id" element={<TicketDetail />} />
      </Route>
      <Route element={<Protected roles={["admin"]} />}>
        <Route path="/users" element={<Users />} />
        <Route path="/audit" element={<Audit />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

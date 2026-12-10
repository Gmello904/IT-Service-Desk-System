# IT Service Desk

A full-stack platform for managing IT support requests: employees raise tickets, technicians work them against SLA deadlines, and admins manage people and review an audit trail.

**Stack:** Python · FastAPI · SQLAlchemy · PostgreSQL · React (Vite) · Docker Compose

## Features

| Requirement | Implementation |
|---|---|
| Create and assign tickets | Any user creates tickets; staff assign to an active technician/admin (`PATCH /api/tickets/{id}`) |
| Track open / pending / resolved | Status workflow with `resolved_at` tracking; filter by status, priority, assignee, overdue, search |
| Priority and response deadlines | `critical / high / medium / low` → first-response and resolution deadlines (see SLA table). Changing priority recalculates deadlines |
| Manage employees and technicians | Admin screen: create users, change roles, deactivate/reactivate |
| Performance dashboard | Open/pending/resolved/overdue/unassigned, SLA compliance, avg response & resolution time, 14-day trend, workload per technician |
| Email notifications | Ticket received, assigned, status changed, new reply (background tasks; SMTP or logged) |
| Audit logs | Logins, ticket create/update (with from → to values), comments, user changes. Admin-only viewer |

### SLA targets

| Priority | First response | Resolution |
|---|---|---|
| Critical | 1 h | 4 h |
| High | 4 h | 8 h |
| Medium | 8 h | 24 h |
| Low | 24 h | 72 h |

Edit `backend/app/sla.py` to change these.

### Roles

- **Employee** – create tickets, see and reply to their own tickets only (internal notes are hidden).
- **Technician** – see all tickets, assign, change status/priority, add internal notes, view dashboard.
- **Admin** – everything above plus user management and the audit log.

## Run it

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| App | http://localhost:3000 |
| API docs (Swagger) | http://localhost:8000/docs |
| Mailhog (see sent emails) | http://localhost:8025 |

Demo logins (seeded on first start):

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | admin123 |
| Technician | tech1@example.com | password123 |
| Employee | alice@example.com | password123 |

Set `SEED_DEMO_DATA=false` to seed only the admin. **Change `SECRET_KEY` and the admin password before any real deployment** (`SECRET_KEY=... docker compose up`).

## Local development

```bash
# backend (SQLite shortcut, no Postgres needed)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
DATABASE_URL=sqlite:///./dev.db uvicorn app.main:app --reload

# frontend (proxies /api to localhost:8000)
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Run the tests (SQLite, no services required):

```bash
cd backend && pytest
```

## Project layout

```
backend/app/
  main.py          app factory, CORS, DB init + seed
  models.py        User, Ticket, Comment, AuditLog
  schemas.py       Pydantic request/response models
  security.py      bcrypt hashing, JWT
  deps.py          auth + role guards
  sla.py           deadline rules
  audit.py         audit helper
  emailer.py       SMTP sender (logs if SMTP_HOST empty)
  routers/         auth, users, tickets, dashboard, audit
backend/tests/     pytest API tests (lifecycle, permissions, SLA, audit)
frontend/src/      React app: Login, Dashboard, Tickets, TicketDetail, TicketNew, Users, Audit
docker-compose.yml db + backend + frontend (nginx) + mailhog
```

## API overview

All endpoints are under `/api` and use `Authorization: Bearer <token>` (obtain via `POST /api/auth/login`, form fields `username` and `password`).

- `GET /auth/me`
- `GET|POST /tickets`, `GET|PATCH /tickets/{id}`, `POST /tickets/{id}/comments`
- `GET /users/technicians`; admin: `GET|POST /users`, `PATCH /users/{id}`
- `GET /dashboard/stats` (staff), `GET /audit` (admin)

## Ideas for next steps

- Alembic migrations instead of `create_all`
- Scheduled job that emails technicians when a ticket nears its SLA deadline
- File attachments, ticket categories managed by admins, CSV export
- Refresh tokens / SSO

import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["SEED_DEMO_DATA"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:  # lifespan creates tables and seeds the admin
        yield c
    Base.metadata.drop_all(bind=engine)


def login(client, email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def admin(client):
    return login(client, "admin@example.com", "admin123")


def make_user(client, admin, email, role, name="Test User"):
    r = client.post(
        "/api/users",
        json={"email": email, "full_name": name, "password": "secret123", "role": role},
        headers=admin,
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_login_and_bad_password(client):
    assert client.post("/api/auth/login", data={"username": "admin@example.com", "password": "nope"}).status_code == 401
    h = login(client, "admin@example.com", "admin123")
    assert client.get("/api/auth/me", headers=h).json()["role"] == "admin"


def test_ticket_lifecycle_and_sla(client, admin):
    tech = make_user(client, admin, "tech@example.com", "technician", "Tech")
    make_user(client, admin, "emp@example.com", "employee", "Emp")
    emp_h = login(client, "emp@example.com", "secret123")
    tech_h = login(client, "tech@example.com", "secret123")

    r = client.post(
        "/api/tickets",
        json={"title": "Printer broken", "description": "Jammed", "priority": "critical"},
        headers=emp_h,
    )
    assert r.status_code == 201
    t = r.json()
    assert t["status"] == "open" and t["assignee"] is None
    # critical: 1h response, 4h resolution
    from datetime import datetime

    created = datetime.fromisoformat(t["created_at"])
    assert (datetime.fromisoformat(t["first_response_due"]) - created).total_seconds() == 3600
    assert (datetime.fromisoformat(t["resolution_due"]) - created).total_seconds() == 4 * 3600

    # employee cannot assign or change status
    assert client.patch(f"/api/tickets/{t['id']}", json={"status": "resolved"}, headers=emp_h).status_code == 403

    # technician assigns, resolves
    r = client.patch(f"/api/tickets/{t['id']}", json={"assignee_id": tech["id"]}, headers=tech_h)
    assert r.status_code == 200 and r.json()["assignee"]["id"] == tech["id"]
    assert r.json()["first_responded_at"] is not None
    r = client.patch(f"/api/tickets/{t['id']}", json={"status": "resolved"}, headers=tech_h)
    assert r.json()["status"] == "resolved" and r.json()["resolved_at"] is not None

    # audit log captured the changes (admin only)
    audit = client.get("/api/audit", params={"entity_type": "ticket", "entity_id": t["id"]}, headers=admin).json()
    actions = [a["action"] for a in audit["items"]]
    assert actions.count("ticket_updated") == 2 and "ticket_created" in actions
    assert client.get("/api/audit", headers=tech_h).status_code == 403


def test_visibility_and_internal_notes(client, admin):
    make_user(client, admin, "a@example.com", "employee", "A")
    make_user(client, admin, "b@example.com", "employee", "B")
    make_user(client, admin, "t@example.com", "technician", "T")
    a, b, t = (login(client, f"{x}@example.com", "secret123") for x in "abt")

    tid = client.post("/api/tickets", json={"title": "VPN down", "description": "x"}, headers=a).json()["id"]
    assert client.get(f"/api/tickets/{tid}", headers=b).status_code == 404
    assert client.get("/api/tickets", headers=b).json()["total"] == 0

    client.post(f"/api/tickets/{tid}/comments", json={"body": "secret note", "is_internal": True}, headers=t)
    client.post(f"/api/tickets/{tid}/comments", json={"body": "public reply"}, headers=t)
    staff_view = client.get(f"/api/tickets/{tid}", headers=t).json()
    owner_view = client.get(f"/api/tickets/{tid}", headers=a).json()
    assert len(staff_view["comments"]) == 2
    assert [c["body"] for c in owner_view["comments"]] == ["public reply"]


def test_dashboard_and_user_admin(client, admin):
    make_user(client, admin, "e@example.com", "employee", "E")
    e = login(client, "e@example.com", "secret123")
    client.post("/api/tickets", json={"title": "Test one", "description": "x", "priority": "low"}, headers=e)
    stats = client.get("/api/dashboard/stats", headers=admin).json()
    assert stats["totals"]["all"] == 1 and stats["totals"]["unassigned"] == 1
    assert client.get("/api/dashboard/stats", headers=e).status_code == 403
    assert client.get("/api/users", headers=e).status_code == 403

    # duplicate email rejected, admin cannot demote self
    r = client.post("/api/users", json={"email": "E@example.com", "full_name": "x", "password": "secret123"}, headers=admin)
    assert r.status_code == 409
    me = client.get("/api/auth/me", headers=admin).json()
    assert client.patch(f"/api/users/{me['id']}", json={"role": "employee"}, headers=admin).status_code == 400

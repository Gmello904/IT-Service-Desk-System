import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .audit import log_action
from .config import settings
from .models import Priority, Role, Status, Ticket, User, utcnow
from .security import hash_password
from .sla import compute_deadlines

CATEGORIES = ["Hardware", "Software", "Network", "Access & Accounts", "Email", "Printing", "Other"]
SAMPLE_TICKETS = [
    ("Laptop will not boot", "My laptop shows a black screen after the manufacturer logo."),
    ("Cannot connect to VPN", "VPN client times out when connecting from home."),
    ("Need access to shared finance drive", "Please grant me read access to the Finance share."),
    ("Outlook keeps asking for password", "Prompted for credentials every few minutes since yesterday."),
    ("Printer on 2nd floor jammed", "Paper jam that I cannot clear, error code 71."),
    ("Install Adobe Acrobat", "Need Acrobat Pro to edit contracts."),
    ("Wi-Fi drops in meeting room B", "Connection drops every 10 minutes during calls."),
    ("Account locked out", "Locked out after too many password attempts."),
    ("Monitor flickering", "External monitor flickers when docked."),
    ("Request new keyboard", "Several keys on my keyboard stopped working."),
    ("Slow computer", "Everything takes forever to open since the last update."),
    ("Shared mailbox missing", "The sales@ shared mailbox disappeared from Outlook."),
]


def seed(db: Session) -> None:
    if db.scalar(select(User.id).limit(1)):
        return

    admin = User(
        email=settings.seed_admin_email.lower(),
        full_name="Admin User",
        hashed_password=hash_password(settings.seed_admin_password),
        role=Role.admin,
        department="IT",
    )
    db.add(admin)
    db.flush()
    log_action(db, None, "seed_admin_created", "user", admin.id)

    if settings.seed_demo_data:
        techs = [
            User(email="tech1@example.com", full_name="Thandi Nkosi", role=Role.technician, department="IT"),
            User(email="tech2@example.com", full_name="Liam van der Merwe", role=Role.technician, department="IT"),
        ]
        employees = [
            User(email="alice@example.com", full_name="Alice Dlamini", role=Role.employee, department="Finance"),
            User(email="bob@example.com", full_name="Bob Smith", role=Role.employee, department="Sales"),
            User(email="carol@example.com", full_name="Carol Naidoo", role=Role.employee, department="HR"),
        ]
        for u in techs + employees:
            u.hashed_password = hash_password("password123")
        db.add_all(techs + employees)
        db.flush()

        rng = random.Random(42)
        now = utcnow()
        for i, (title, desc) in enumerate(SAMPLE_TICKETS):
            created = now - timedelta(hours=rng.randint(1, 24 * 10))
            priority = rng.choice(list(Priority))
            status = rng.choice([Status.open, Status.open, Status.pending, Status.resolved])
            response_due, resolution_due = compute_deadlines(priority, created)
            t = Ticket(
                title=title,
                description=desc,
                category=rng.choice(CATEGORIES),
                priority=priority,
                status=status,
                requester_id=rng.choice(employees).id,
                assignee_id=rng.choice(techs).id if status != Status.open or i % 2 else None,
                created_at=created,
                updated_at=created,
                first_response_due=response_due,
                resolution_due=resolution_due,
            )
            if t.assignee_id:
                t.first_responded_at = created + timedelta(minutes=rng.randint(10, 60 * 6))
            if status == Status.resolved:
                t.assignee_id = t.assignee_id or techs[0].id
                t.first_responded_at = t.first_responded_at or created + timedelta(minutes=30)
                t.resolved_at = created + timedelta(hours=rng.randint(1, 48))
            db.add(t)
            db.flush()
            log_action(db, t.requester_id, "ticket_created", "ticket", t.id, {"priority": priority.value})
    db.commit()

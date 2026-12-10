from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_staff
from ..models import Priority, Role, Status, Ticket, User, utcnow

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
def stats(db: Session = Depends(get_db), _: User = Depends(require_staff)):
    now = utcnow()
    tickets = db.scalars(select(Ticket)).all()

    by_status = Counter(t.status.value for t in tickets)
    by_priority = Counter(t.priority.value for t in tickets if t.status != Status.resolved)

    open_tickets = [t for t in tickets if t.status != Status.resolved]
    overdue = [t for t in open_tickets if t.resolution_due < now]
    unassigned = [t for t in open_tickets if t.assignee_id is None]

    resolved = [t for t in tickets if t.status == Status.resolved and t.resolved_at]
    avg_resolution_hours = (
        round(sum((t.resolved_at - t.created_at).total_seconds() for t in resolved) / len(resolved) / 3600, 1)
        if resolved
        else None
    )
    within_sla = sum(1 for t in resolved if t.resolved_at <= t.resolution_due)
    sla_compliance = round(100 * within_sla / len(resolved), 1) if resolved else None

    responded = [t for t in tickets if t.first_responded_at]
    avg_response_hours = (
        round(sum((t.first_responded_at - t.created_at).total_seconds() for t in responded) / len(responded) / 3600, 1)
        if responded
        else None
    )

    # Tickets created per day for the last 14 days
    today = now.date()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    created = Counter(t.created_at.date() for t in tickets)
    closed = Counter(t.resolved_at.date() for t in resolved)
    trend = [{"date": d.isoformat(), "created": created.get(d, 0), "resolved": closed.get(d, 0)} for d in days]

    staff = db.scalars(select(User).where(User.role.in_([Role.admin, Role.technician]), User.is_active.is_(True))).all()
    workload = []
    for s in staff:
        mine = [t for t in tickets if t.assignee_id == s.id]
        workload.append(
            {
                "id": s.id,
                "name": s.full_name,
                "open": sum(1 for t in mine if t.status == Status.open),
                "pending": sum(1 for t in mine if t.status == Status.pending),
                "resolved": sum(1 for t in mine if t.status == Status.resolved),
            }
        )
    workload.sort(key=lambda w: w["open"] + w["pending"], reverse=True)

    return {
        "totals": {
            "all": len(tickets),
            "open": by_status.get("open", 0),
            "pending": by_status.get("pending", 0),
            "resolved": by_status.get("resolved", 0),
            "overdue": len(overdue),
            "unassigned": len(unassigned),
        },
        "by_priority": {p.value: by_priority.get(p.value, 0) for p in Priority},
        "avg_resolution_hours": avg_resolution_hours,
        "avg_first_response_hours": avg_response_hours,
        "sla_compliance_pct": sla_compliance,
        "trend": trend,
        "workload": workload,
    }

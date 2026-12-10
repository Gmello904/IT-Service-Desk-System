from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..audit import log_action
from ..database import get_db
from ..deps import get_current_user
from ..emailer import send_email
from ..models import Comment, Priority, Role, Status, Ticket, User, utcnow
from ..schemas import (
    CommentCreate,
    CommentOut,
    TicketCreate,
    TicketDetail,
    TicketOut,
    TicketPage,
    TicketUpdate,
)
from ..sla import compute_deadlines

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

STAFF = (Role.admin, Role.technician)


def _is_staff(user: User) -> bool:
    return user.role in STAFF


def _decorate(ticket: Ticket) -> Ticket:
    """Attach computed SLA breach flags for serialisation."""
    now = utcnow()
    responded = ticket.first_responded_at or now
    resolved = ticket.resolved_at or now
    ticket.response_breached = responded > ticket.first_response_due
    ticket.resolution_breached = resolved > ticket.resolution_due
    return ticket


def _load(db: Session, ticket_id: int, user: User) -> Ticket:
    ticket = db.scalar(
        select(Ticket)
        .options(selectinload(Ticket.comments).selectinload(Comment.author))
        .where(Ticket.id == ticket_id)
    )
    if not ticket or (not _is_staff(user) and ticket.requester_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")
    return ticket


def _ticket_ref(t: Ticket) -> str:
    return f"[Ticket #{t.id}] {t.title}"


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    data: TicketCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    now = utcnow()
    response_due, resolution_due = compute_deadlines(data.priority, now)
    ticket = Ticket(
        title=data.title,
        description=data.description,
        category=data.category,
        priority=data.priority,
        requester_id=user.id,
        created_at=now,
        first_response_due=response_due,
        resolution_due=resolution_due,
    )
    db.add(ticket)
    db.flush()
    log_action(db, user.id, "ticket_created", "ticket", ticket.id, {"priority": data.priority.value})
    db.commit()
    db.refresh(ticket)

    background.add_task(
        send_email,
        user.email,
        f"{_ticket_ref(ticket)} received",
        f"Hi {user.full_name},\n\nWe've received your request and will respond by "
        f"{response_due:%Y-%m-%d %H:%M} UTC.\n\nPriority: {ticket.priority.value}\n\n{ticket.description}",
    )
    return _decorate(ticket)


@router.get("", response_model=TicketPage)
def list_tickets(
    status_: Status | None = Query(None, alias="status"),
    priority: Priority | None = None,
    assignee_id: int | None = None,
    mine: bool = False,
    unassigned: bool = False,
    overdue: bool = False,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Ticket)
    if not _is_staff(user):
        stmt = stmt.where(Ticket.requester_id == user.id)
    elif mine:
        stmt = stmt.where(Ticket.assignee_id == user.id)

    if status_:
        stmt = stmt.where(Ticket.status == status_)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)
    if assignee_id is not None and _is_staff(user):
        stmt = stmt.where(Ticket.assignee_id == assignee_id)
    if unassigned:
        stmt = stmt.where(Ticket.assignee_id.is_(None))
    if overdue:
        stmt = stmt.where(Ticket.status != Status.resolved, Ticket.resolution_due < utcnow())
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Ticket.title.ilike(like), Ticket.description.ilike(like)))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.options(selectinload(Ticket.requester), selectinload(Ticket.assignee))
        .order_by(Ticket.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return TicketPage(items=[_decorate(t) for t in rows], total=total, page=page, page_size=page_size)


@router.get("/{ticket_id}", response_model=TicketDetail)
def get_ticket(ticket_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = _load(db, ticket_id, user)
    if not _is_staff(user):
        ticket.comments = [c for c in ticket.comments if not c.is_internal]
    return _decorate(ticket)


@router.patch("/{ticket_id}", response_model=TicketDetail)
def update_ticket(
    ticket_id: int,
    data: TicketUpdate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = _load(db, ticket_id, user)
    changes = data.model_dump(exclude_unset=True)
    notifications: list[tuple[list[str], str, str]] = []
    audit: dict[str, dict] = {}

    if not _is_staff(user):
        # Requesters may only edit the text of their own open ticket.
        allowed = {"title", "description", "category"}
        if set(changes) - allowed or ticket.status == Status.resolved:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only edit title/description of an unresolved ticket")
        for field in allowed & set(changes):
            if getattr(ticket, field) != changes[field]:
                audit[field] = {"from": getattr(ticket, field), "to": changes[field]}
                setattr(ticket, field, changes[field])
    else:
        for field in ("title", "description", "category"):
            if field in changes and changes[field] != getattr(ticket, field):
                audit[field] = {"from": getattr(ticket, field), "to": changes[field]}
                setattr(ticket, field, changes[field])

        if "priority" in changes and changes["priority"] != ticket.priority:
            old = ticket.priority
            ticket.priority = changes["priority"]
            # Re-base deadlines on creation time, but never move a deadline already breached back into the past
            ticket.first_response_due, ticket.resolution_due = compute_deadlines(ticket.priority, ticket.created_at)
            audit["priority"] = {"from": old.value, "to": ticket.priority.value}

        if data.unassign and ticket.assignee_id is not None:
            audit["assignee"] = {"from": ticket.assignee_id, "to": None}
            ticket.assignee_id = None
        elif data.assignee_id is not None and data.assignee_id != ticket.assignee_id:
            assignee = db.get(User, data.assignee_id)
            if not assignee or not assignee.is_active or assignee.role not in STAFF:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Assignee must be an active technician or admin")
            audit["assignee"] = {"from": ticket.assignee_id, "to": assignee.id}
            ticket.assignee_id = assignee.id
            if ticket.first_responded_at is None:
                ticket.first_responded_at = utcnow()
            notifications.append(
                (
                    [assignee.email],
                    f"{_ticket_ref(ticket)} assigned to you",
                    f"Priority: {ticket.priority.value}\nResolve by: {ticket.resolution_due:%Y-%m-%d %H:%M} UTC\n\n{ticket.description}",
                )
            )

        if "status" in changes and changes["status"] != ticket.status:
            old = ticket.status
            ticket.status = changes["status"]
            audit["status"] = {"from": old.value, "to": ticket.status.value}
            if ticket.first_responded_at is None:
                ticket.first_responded_at = utcnow()
            if ticket.status == Status.resolved:
                ticket.resolved_at = utcnow()
            else:
                ticket.resolved_at = None
            notifications.append(
                (
                    [ticket.requester.email],
                    f"{_ticket_ref(ticket)} is now {ticket.status.value}",
                    f"Hi {ticket.requester.full_name},\n\nYour ticket status changed from {old.value} to {ticket.status.value}.",
                )
            )

    if audit:
        log_action(db, user.id, "ticket_updated", "ticket", ticket.id, audit)
        ticket.updated_at = utcnow()
    db.commit()
    db.refresh(ticket)

    for to, subject, body in notifications:
        background.add_task(send_email, to, subject, body)
    return _decorate(ticket)


@router.post("/{ticket_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    ticket_id: int,
    data: CommentCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = _load(db, ticket_id, user)
    internal = data.is_internal and _is_staff(user)
    comment = Comment(ticket_id=ticket.id, author_id=user.id, body=data.body, is_internal=internal)
    db.add(comment)

    if _is_staff(user) and ticket.first_responded_at is None and not internal:
        ticket.first_responded_at = utcnow()
    ticket.updated_at = utcnow()
    db.flush()
    log_action(db, user.id, "comment_added", "ticket", ticket.id, {"internal": internal})
    db.commit()
    db.refresh(comment)

    if not internal:
        if _is_staff(user):
            recipients, who = [ticket.requester.email], "Support"
        else:
            recipients = [ticket.assignee.email] if ticket.assignee else []
            who = ticket.requester.full_name
        background.add_task(send_email, recipients, f"{_ticket_ref(ticket)} – new reply", f"{who} wrote:\n\n{data.body}")
    return comment

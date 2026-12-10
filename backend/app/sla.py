from datetime import datetime, timedelta

from .models import Priority

# (first response hours, resolution hours) per priority
SLA_HOURS: dict[Priority, tuple[int, int]] = {
    Priority.critical: (1, 4),
    Priority.high: (4, 8),
    Priority.medium: (8, 24),
    Priority.low: (24, 72),
}


def compute_deadlines(priority: Priority, start: datetime) -> tuple[datetime, datetime]:
    response_h, resolution_h = SLA_HOURS[priority]
    return start + timedelta(hours=response_h), start + timedelta(hours=resolution_h)

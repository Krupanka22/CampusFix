import re
from datetime import timedelta
from difflib import SequenceMatcher
from django.db import transaction, models
from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import (
    Assignment,
    AuditLog,
    Category,
    Complaint,
    Event,
    Feedback,
    Notification,
    User,
    timezone,
)

HOURS = {"Critical": 4, "High": 24, "Medium": 72, "Low": 168}
CLOSED = ["Closed", "Rejected"]


def scope(user):
    rows = Complaint.objects.select_related(
        "student", "location__building", "location__department", "category"
    )
    if user.role == "admin":
        return rows
    if user.role == "hod":
        return rows.filter(location__department=user.department)
    if user.role == "staff":
        # A subquery avoids multiplying analytics rows after reassignment.
        return rows.filter(
            pk__in=Assignment.objects.filter(staff=user).values("complaint_id")
        )
    return rows.filter(student=user)


def classify(category, text):
    if re.search(
        r"exposed (electrical )?wir|sparking|electric shock|major (water )?leak|smoke|gas leak",
        text,
        re.I,
    ):
        return "Critical"
    return category.priority


def duplicates(location, category, text):
    rows = Complaint.objects.filter(
        location=location,
        category=category,
        created__gte=timezone.now() - timedelta(days=60),
    ).exclude(status__in=CLOSED)
    return [
        c
        for c in rows
        if SequenceMatcher(
            None, text.lower(), (c.title + " " + c.description).lower()
        ).ratio()
        >= 0.48
    ][:5]


def notify(c, message, at=None):
    recipients = {
        c.student_id,
        *c.followers.values_list("pk", flat=True),
        *c.assignments.filter(ended=None).values_list("staff_id", flat=True),
        *User.objects.filter(
            models.Q(role="admin")
            | models.Q(role="hod", department=c.location.department_id)
        ).values_list("pk", flat=True),
    }
    Notification.objects.bulk_create(
        [
            Notification(
                recipient_id=i,
                complaint=c,
                message=message[:240],
                created=at or timezone.now(),
            )
            for i in User.objects.filter(
                pk__in=recipients, is_active=True, notifications_enabled=True
            ).values_list("pk", flat=True)
        ]
    )


def record(c, user, old, note, at):
    Event.objects.create(
        complaint=c, by=user, previous=old, status=c.status, remarks=note, created=at
    )
    AuditLog.objects.create(
        by=user,
        action=c.status,
        entity="Complaint",
        entity_id=c.pk,
        metadata={"previous": old, "remarks": note},
        created=at,
    )
    notify(c, f"{c.ticket} · {c.status}", at)


@transaction.atomic
def submit(user, title, description, location, category, at=None):
    if user.role != "student":
        raise PermissionDenied()
    if not 3 <= len(title.strip()) <= 150 or not 10 <= len(description.strip()) <= 8000:
        raise ValidationError(
            "Enter a title (3–150 characters) and description (10–8000 characters)."
        )
    at = at or timezone.now()
    priority = classify(category, title + " " + description)
    hours = category.hours if priority == category.priority else HOURS[priority]
    c = Complaint.objects.create(
        student=user,
        title=title.strip(),
        description=description.strip(),
        category=category,
        location=location,
        priority=priority,
        created=at,
        deadline=at + timedelta(hours=hours),
    )
    record(c, user, "", "Report received", at)
    return c


@transaction.atomic
def transition(c, user, target, note="", staff=None, rating=None, at=None):
    at = at or timezone.now()
    c = Complaint.objects.select_for_update().get(pk=c.pk)
    old = c.status
    allowed = {
        "Under review": ("admin", ["Submitted", "Reopened"]),
        "Rejected": ("admin", ["Under review"]),
        "Assigned": ("admin", ["Under review", "Assigned", "In progress"]),
        "In progress": ("staff", ["Assigned"]),
        "Resolved": ("staff", ["In progress"]),
        "Closed": ("student", ["Awaiting verification"]),
        "Reopened": ("student", ["Awaiting verification"]),
    }
    if target not in allowed or user.role != allowed[target][0]:
        raise PermissionDenied()
    if old not in allowed[target][1]:
        raise ValidationError("This transition is unavailable in the current state.")
    if user.role == "student" and c.student_id != user.pk:
        raise PermissionDenied()
    if (
        user.role == "staff"
        and not c.assignments.filter(staff=user, ended=None).exists()
    ):
        raise PermissionDenied()
    if target in ["Rejected", "Reopened"] and not note.strip():
        raise ValidationError("Explain the reason.")
    if target == "Assigned":
        if (
            not staff
            or staff.role != "staff"
            or not staff.is_active
            or not staff.available
        ):
            raise ValidationError("Choose available maintenance staff.")
        c.assignments.filter(ended=None).update(ended=at)
        Assignment.objects.create(complaint=c, staff=staff, by=user, created=at)
    if target == "Closed":
        if str(rating) not in ["1", "2", "3", "4", "5"]:
            raise ValidationError("Rate the repair from 1 to 5.")
        Feedback.objects.create(complaint=c, rating=rating, message=note, created=at)
        c.closed = at
    if target == "Reopened":
        c.resolved = None
    c.status = target
    if target == "Resolved":
        c.resolved = at
    c.save()
    record(c, user, old, note, at)
    if target == "Resolved":
        c.assignments.filter(ended=None).update(ended=at)
        c.status = "Awaiting verification"
        c.save()
        record(c, user, target, "Repair ready for inspection", at)
    return c


def monitor_deadlines(now=None):
    """Durable, idempotent alerts, including reports still awaiting assignment."""
    now = now or timezone.now()
    count = 0
    for c in (
        Complaint.objects.filter(deadline__lte=now + timedelta(hours=24))
        .exclude(status__in=CLOSED + ["Resolved", "Awaiting verification"])
        .select_related("location")
    ):
        overdue = c.deadline < now
        kind = "overdue" if overdue else "due"
        event_key = f"sla:{kind}:{c.deadline.isoformat()}"
        recipients = User.objects.filter(
            is_active=True, notifications_enabled=True
        ).filter(
            models.Q(role="admin")
            | models.Q(role="hod", department=c.location.department_id)
            | models.Q(pk__in=c.assignments.filter(ended=None).values("staff_id"))
        )
        for recipient in recipients:
            _, created = Notification.objects.get_or_create(
                complaint=c,
                recipient=recipient,
                event_key=event_key,
                defaults={
                    "message": f"{c.ticket} · "
                    + ("Deadline passed" if overdue else "Due within 24 hours")
                },
            )
            count += created
    return count

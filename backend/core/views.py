import csv
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.core.exceptions import ValidationError as DjangoError
from django.db import transaction, connection, IntegrityError
from django.db.models import Count, Avg, F, Q
from django.http import FileResponse, HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import PermissionDenied, ValidationError, Throttled
from rest_framework.response import Response
from . import models as m
from .services import (
    scope,
    submit,
    transition,
    duplicates,
    classify,
    CLOSED,
    notify,
    record,
    monitor_deadlines,
)

from .metrics import service_metrics
from .schema import endpoint
from .serializers import (
    Credentials,
    Registration,
    ProfileInput,
    PasswordInput,
    ReportInput,
    PreviewInput,
    ActionInput,
    NotificationInput,
    FilterInput,
    validated,
)
from .throttles import CredentialThrottle


@endpoint("Current user profile photograph")
@api_view(["GET"])
def avatar(r):
    if not r.user.avatar:
        raise ValidationError("No profile image.")
    return FileResponse(r.user.avatar.open("rb"))


def person(u):
    return dict(
        id=u.pk,
        name=u.get_full_name() or u.email,
        email=u.email,
        role=u.role,
        department=u.department_id,
        avatar=bool(u.avatar),
        phone=u.phone,
        notifications_enabled=u.notifications_enabled,
    )


@endpoint("Health")
@api_view(["GET"])
@permission_classes([AllowAny])
def health(r):
    with connection.cursor() as cur:
        cur.execute("SELECT 1")
    return Response(
        {
            "ok": True,
            "service": "campusfix",
            "demo": settings.DEMO,
            "csrf": get_token(r),
            "user": person(r.user) if r.user.is_authenticated else None,
        }
    )


@endpoint("Auth")
@api_view(["POST"])
@permission_classes([AllowAny])
def auth(r, op):
    from rest_framework.authentication import SessionAuthentication

    SessionAuthentication().enforce_csrf(r)
    d = r.data
    if op in ["login", "register"]:
        throttle = CredentialThrottle()
        if not throttle.allow_request(r, None):
            raise Throttled(wait=throttle.wait())
        d = validated(Registration if op == "register" else Credentials, d)
    email = d.get("email", "")
    password = d.get("password", "")
    if op == "login":
        u = authenticate(r, username=email, password=password)
        if not u:
            raise ValidationError("Incorrect email or password.")
        login(r, u)
    elif op == "register":
        if m.User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Email already registered.")
        try:
            with transaction.atomic():
                u = m.User.objects.create_user(
                    username=email, email=email, password=password, first_name=d["name"]
                )
        except IntegrityError:
            raise ValidationError("Email already registered.")
        login(r, u)
    elif not r.user.is_authenticated:
        raise PermissionDenied()
    elif op == "logout":
        logout(r)
        return Response({"ok": True})
    elif op == "password":
        d = validated(PasswordInput, d)
        u = r.user
        if not u.check_password(d["current"]):
            raise ValidationError(
                "Check your current password and enter at least 10 characters for the new password."
            )
        u.set_password(d["password"])
        u.save()
        update_session_auth_hash(r, u)
    elif op == "avatar":
        u = r.user
        f = r.FILES.get("image")
        if not f or f.size > 5 * 1024**2:
            raise ValidationError("Choose an image under 5 MB.")
        try:
            img = serializers.ImageField().run_validation(f)
        except DjangoError:
            raise ValidationError("Invalid image.")
        if img.image.format not in ["PNG", "JPEG", "WEBP"]:
            raise ValidationError("Use PNG, JPEG or WebP.")
        u.avatar = img
        u.save()
    elif op == "profile":
        d = validated(ProfileInput, d)
        u = r.user
        u.first_name = d.get("name", u.first_name)[:150]
        u.phone = d.get("phone", u.phone)[:24]
        u.notifications_enabled = d.get(
            "notifications_enabled", u.notifications_enabled
        )
        u.save()
    else:
        raise ValidationError("Unknown operation.")
    return Response(person(u))


@endpoint("Catalog")
@api_view(["GET"])
def catalog(r):
    data = {
        name: list(model.objects.values())
        for name, model in [
            ("departments", m.Department),
            ("buildings", m.Building),
            ("locations", m.Location),
            ("categories", m.Category),
        ]
    }
    if r.user.role == "admin":
        data["staff"] = [
            dict(
                id=u.pk,
                name=u.get_full_name(),
                specialization=u.specialization,
                active=u.active,
            )
            for u in m.User.objects.filter(role="staff", available=True, is_active=True)
            .annotate(active=Count("assignment", filter=Q(assignment__ended=None)))
            .order_by("active")
        ]
    return Response(data)


def summary(c):
    return dict(
        id=c.pk,
        ticket=c.ticket,
        title=c.title,
        status=c.status,
        priority=c.priority,
        category=c.category.name,
        department=c.location.department.name,
        building=c.location.building.name,
        location=str(c.location),
        created=c.created,
        deadline=c.deadline,
        resolved=c.resolved,
    )


def filtered(r):
    params = r.GET.dict()
    for key in ["from", "to"]:
        value = params.pop(key, None)
        if value:
            params[key + "_date"] = value
    validated(FilterInput, params)
    q = scope(r.user)
    for key, field in [
        ("status", "status"),
        ("priority", "priority"),
        ("category", "category__name"),
        ("department", "location__department__name"),
        ("from", "created__date__gte"),
        ("to", "created__date__lte"),
    ]:
        if r.GET.get(key):
            try:
                q = q.filter(**{field: r.GET[key]})
            except DjangoError:
                raise ValidationError("Enter a valid date.")
    if s := r.GET.get("search"):
        expr = Q(title__icontains=s) | Q(description__icontains=s)
        if s.upper().startswith("CF-") and s.split("-")[-1].isdigit():
            expr |= Q(pk=int(s.split("-")[-1]))
        q = q.filter(expr)
    return q.order_by(
        {"oldest": "created", "deadline": "deadline", "title": "title"}.get(
            r.GET.get("sort"), "-created"
        ),
        "pk",
    )


@endpoint("Complaints")
@api_view(["GET", "POST"])
@transaction.atomic
def complaints(r):
    if r.method == "GET":
        q = filtered(r)
        try:
            page = max(1, int(r.GET.get("page", 1)))
        except ValueError:
            raise ValidationError("Invalid page.")
        return Response(
            {
                "count": q.count(),
                "rows": [summary(c) for c in q[(page - 1) * 12 : page * 12]],
            }
        )
    if r.user.role != "student":
        raise PermissionDenied()
    d = validated(ReportInput, r.data)
    c = submit(r.user, d["title"], d["description"], d["location"], d["category"])
    upload(c, r, "Reported")
    return Response(summary(c), status=201)


def upload(c, r, kind):
    files = r.FILES.getlist("images")
    if len(files) > 5:
        raise ValidationError("Choose up to five images.")
    checked = []
    for f in files:
        if f.size > 5 * 1024**2:
            raise ValidationError("Image limit is 5 MB.")
        try:
            img = serializers.ImageField().run_validation(f)
        except DjangoError:
            raise ValidationError("Upload a valid JPEG, PNG or WebP image.")
        if img.image.format not in ["PNG", "JPEG", "WEBP"]:
            raise ValidationError("Use PNG, JPEG or WebP images.")
        checked.append(img)
    for img in checked:
        m.Attachment.objects.create(complaint=c, by=r.user, kind=kind, file=img)


@endpoint("Preview")
@api_view(["POST"])
def preview(r):
    if r.user.role != "student":
        raise PermissionDenied()
    d = validated(PreviewInput, r.data)
    loc, cat = d["location"], d["category"]
    text = d["title"] + " " + d["description"]
    matches = duplicates(loc, cat, text)
    if d.get("follow"):
        c = next((x for x in matches if x.pk == d["follow"]), None)
        if not c:
            raise ValidationError("No matching report.")
        c.followers.add(r.user)
        m.Notification.objects.get_or_create(
            recipient=r.user,
            complaint=c,
            event_key="follow",
            defaults={"message": f"Following {c.ticket}: {c.status}"},
        )
    return Response(
        {
            "priority": classify(cat, text),
            "matches": [
                {"id": c.pk, "ticket": c.ticket, "status": c.status} for c in matches
            ],
        }
    )


@endpoint("Detail")
@api_view(["GET", "POST"])
@transaction.atomic
def detail(r, pk):
    c = get_object_or_404(scope(r.user), pk=pk)
    if r.method == "POST":
        c = m.Complaint.objects.select_for_update().get(pk=c.pk)
        d = validated(ActionInput, r.data)
        note = d["remarks"]
        op = d.get("op")
        if op == "transition":
            staff = d.get("staff")
            c = transition(c, r.user, d.get("target"), note, staff, d.get("rating"))
            if r.FILES:
                if d.get("target") != "Resolved":
                    raise ValidationError("Evidence belongs on the resolution step.")
                upload(c, r, "Repaired")
        elif op == "priority" and r.user.role == "admin":
            if not note or d.get("priority") not in m.PRIORITIES:
                raise ValidationError("Choose a priority and provide a reason.")
            c.priority = d["priority"]
            from .services import HOURS

            c.deadline = c.created + timedelta(hours=HOURS[c.priority])
            c.save()
            record(
                c,
                r.user,
                c.status,
                "Priority changed to " + c.priority + ": " + note,
                m.timezone.now(),
            )
            m.AuditLog.objects.create(
                by=r.user,
                action="Priority override",
                entity="Complaint",
                entity_id=c.pk,
                metadata={"reason": note, "priority": c.priority},
            )
        elif op in ["comment", "escalate"]:
            if op == "escalate":
                if (
                    r.user.role != "hod"
                    or c.deadline >= m.timezone.now()
                    or c.resolved
                    or c.status in CLOSED
                ):
                    raise PermissionDenied()
                note = "Escalated by department head. " + note
                for admin in m.User.objects.filter(role="admin", is_active=True):
                    m.Notification.objects.create(
                        recipient=admin, complaint=c, message=c.ticket + " escalated"
                    )
            if not note:
                raise ValidationError("Enter a message.")
            m.Comment.objects.create(complaint=c, by=r.user, message=note)
            notify(
                c,
                f"{c.ticket} · New comment from {r.user.get_full_name() or r.user.email}",
            )
        else:
            raise PermissionDenied()
    assignment = c.assignments.select_related("staff").order_by("-created").first()
    return Response(
        {
            **summary(c),
            "description": c.description,
            "student": c.student.get_full_name(),
            "staff": assignment.staff.get_full_name() if assignment else None,
            "staffId": assignment.staff_id if assignment else None,
            "events": list(
                c.events.order_by("created", "id").values(
                    "status", "remarks", "created", "by__first_name"
                )
            ),
            "comments": list(
                c.comments.order_by("created").values(
                    "message", "created", "by__first_name"
                )
            ),
            "images": list(c.images.values("id", "kind")),
            "rating": getattr(getattr(c, "feedback", None), "rating", None),
        }
    )


@endpoint("Image")
@api_view(["GET"])
def image(r, pk):
    f = get_object_or_404(m.Attachment, pk=pk, complaint__in=scope(r.user))
    return FileResponse(
        f.file.open("rb"),
        content_type="image/"
        + (
            "jpeg"
            if f.file.name.lower().endswith((".jpg", ".jpeg"))
            else f.file.name.split(".")[-1].lower()
        ),
    )


@endpoint("Notifications")
@api_view(["GET", "POST"])
def notifications(r):
    from django.core.cache import cache

    if cache.add("campusfix:deadline-scan", True, timeout=60):
        monitor_deadlines()
    q = m.Notification.objects.filter(recipient=r.user)
    if r.method == "POST":
        d = validated(NotificationInput, r.data)
        if d.get("id"):
            notification = get_object_or_404(q, pk=d["id"])
            notification.read = True
            notification.save(update_fields=["read"])
        else:
            q.update(read=True)
    accessible = scope(r.user).values("pk")
    rows = list(
        q.order_by("-created")
        .annotate(
            can_open=m.models.Exists(
                accessible.filter(pk=m.models.OuterRef("complaint_id"))
            )
        )
        .values("id", "message", "read", "created", "complaint_id", "can_open")
    )
    return Response({"unread": q.filter(read=False).count(), "rows": rows})


@endpoint("Analytics")
@api_view(["GET"])
def analytics(r):
    q = filtered(r).order_by()
    now = m.timezone.now()
    done = q.filter(resolved__isnull=False)
    active = q.exclude(status__in=CLOSED + ["Awaiting verification", "Resolved"])

    def groups(field):
        return list(
            q.values(name=F(field))
            .annotate(value=Count("pk"))
            .order_by("-value", "name")
        )

    from django.db.models.functions import TruncMonth

    elapsed = done.aggregate(v=Avg(F("resolved") - F("created")))["v"]
    return Response(
        dict(
            **service_metrics(q),
            total=q.count(),
            active=active.count(),
            resolved=done.count(),
            critical=active.filter(priority="Critical").count(),
            overdue=active.filter(deadline__lt=now).count(),
            soon=active.filter(
                deadline__range=(now, now + timedelta(hours=24))
            ).count(),
            verification=q.filter(status="Awaiting verification").count(),
            hours=round(elapsed.total_seconds() / 3600, 1) if elapsed else None,
            sla=(
                round(
                    100
                    * done.filter(resolved__lte=F("deadline")).count()
                    / done.count()
                )
                if done.exists()
                else None
            ),
            satisfaction=q.aggregate(v=Avg("feedback__rating"))["v"],
            categories=groups("category__name"),
            statuses=groups("status"),
            departments=groups("location__department__name"),
            priorities=groups("priority"),
            buildings=groups("location__building__name"),
            months=list(
                q.annotate(name=TruncMonth("created"))
                .values("name")
                .annotate(value=Count("pk"))
                .order_by("name")
            ),
            recurring=list(
                q.values(
                    "location_id",
                    "category_id",
                    "location__name",
                    "category__name",
                    "location__number",
                )
                .annotate(value=Count("pk"))
                .filter(value__gt=1)
                .order_by("-value")[:10]
            ),
        )
    )


@endpoint("Report")
@api_view(["GET"])
def report(r):
    if r.user.role not in ["admin", "hod"]:
        raise PermissionDenied()
    out = HttpResponse(content_type="text/csv")
    out["Content-Disposition"] = 'attachment; filename="campusfix-report.csv"'
    w = csv.writer(out)
    w.writerow(["Ticket", "Title", "Department", "Status", "Priority", "Deadline"])
    for c in filtered(r):
        values = [
            c.ticket,
            c.title,
            c.location.department.name,
            c.status,
            c.priority,
            c.deadline.isoformat(),
        ]
        w.writerow(
            [
                (
                    "'" + value
                    if value.lstrip().startswith(("=", "+", "-", "@"))
                    else value
                )
                for value in values
            ]
        )
    return out


@endpoint("Audit")
@api_view(["GET"])
def audit(r):
    if r.user.role != "admin":
        raise PermissionDenied()
    return Response(
        list(
            m.AuditLog.objects.order_by("-created").values(
                "action", "entity", "entity_id", "by__email", "created", "metadata"
            )[:500]
        )
    )


@endpoint("Public campus service statistics")
@api_view(["GET"])
@permission_classes([AllowAny])
def campus_stats(r):
    """Aggregate counts only; no identifying report or account data is public."""
    q = m.Complaint.objects.all()
    done = q.filter(resolved__isnull=False)
    active = q.exclude(status__in=CLOSED + ["Awaiting verification", "Resolved"])
    total_done = done.count()
    return Response(
        {
            "active": active.count(),
            "overdue": active.filter(deadline__lt=m.timezone.now()).count(),
            "sla": (
                round(
                    100 * done.filter(resolved__lte=F("deadline")).count() / total_done
                )
                if total_done
                else None
            ),
            "satisfaction": q.aggregate(value=Avg("feedback__rating"))["value"],
        }
    )

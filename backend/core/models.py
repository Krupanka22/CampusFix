from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.db.models.functions import Lower


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=12, unique=True)

    def __str__(self):
        return self.name


class User(AbstractUser):
    role = models.CharField(
        max_length=12,
        choices=[(s, s) for s in ("student", "staff", "admin", "hod")],
        default="student",
    )
    email = models.EmailField(unique=True)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, null=True, blank=True
    )
    specialization = models.CharField(max_length=80, blank=True)
    available = models.BooleanField(default=True)
    avatar = models.ImageField(upload_to="profiles", blank=True)
    phone = models.CharField(max_length=24, blank=True)
    notifications_enabled = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="unique_user_email_casefold"),
            models.CheckConstraint(
                condition=models.Q(role__in=["student", "staff", "admin", "hod"]),
                name="valid_user_role",
            ),
        ]


class Building(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=12, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Location(models.Model):
    building = models.ForeignKey(Building, on_delete=models.PROTECT)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    floor = models.IntegerField()
    number = models.CharField(max_length=20)
    name = models.CharField(max_length=80)

    class Meta:
        unique_together = [("building", "number")]

    def __str__(self):
        return f"{self.building} · {self.number} · {self.name}"


PRIORITIES = ["Low", "Medium", "High", "Critical"]
STATES = [
    "Submitted",
    "Under review",
    "Assigned",
    "In progress",
    "Resolved",
    "Awaiting verification",
    "Closed",
    "Reopened",
    "Rejected",
]


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    priority = models.CharField(max_length=12, choices=[(v, v) for v in PRIORITIES])
    hours = models.PositiveIntegerField(default=72)
    description = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(hours__gte=1), name="positive_sla_hours"
            ),
            models.CheckConstraint(
                condition=models.Q(priority__in=PRIORITIES),
                name="valid_category_priority",
            ),
        ]

    def __str__(self):
        return self.name


class Complaint(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()
    student = models.ForeignKey(User, on_delete=models.PROTECT)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    priority = models.CharField(max_length=12, choices=[(v, v) for v in PRIORITIES])
    status = models.CharField(
        max_length=30,
        default="Submitted",
        db_index=True,
        choices=[(v, v) for v in STATES],
    )
    created = models.DateTimeField(default=timezone.now, db_index=True)
    updated = models.DateTimeField(auto_now=True)
    deadline = models.DateTimeField(db_index=True)
    resolved = models.DateTimeField(null=True)
    closed = models.DateTimeField(null=True)
    followers = models.ManyToManyField(User, related_name="followed", blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=STATES), name="valid_complaint_status"
            ),
            models.CheckConstraint(
                condition=models.Q(priority__in=PRIORITIES),
                name="valid_complaint_priority",
            ),
            models.CheckConstraint(
                condition=models.Q(deadline__gte=models.F("created")),
                name="valid_complaint_deadline",
            ),
        ]
        indexes = [
            models.Index(
                fields=["location", "category", "created"],
                name="complaint_duplicate_lookup",
            )
        ]

    @property
    def ticket(self):
        return f"CF-{self.created.year}-{self.pk:04d}"


class Assignment(models.Model):
    complaint = models.ForeignKey(
        Complaint, related_name="assignments", on_delete=models.CASCADE
    )
    staff = models.ForeignKey(User, on_delete=models.PROTECT)
    by = models.ForeignKey(User, related_name="+", on_delete=models.PROTECT)
    created = models.DateTimeField(default=timezone.now)
    ended = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["complaint"],
                condition=models.Q(ended=None),
                name="one_current_assignment",
            ),
            models.CheckConstraint(
                condition=models.Q(ended__isnull=True)
                | models.Q(ended__gte=models.F("created")),
                name="valid_assignment_end",
            ),
        ]


class Event(models.Model):
    complaint = models.ForeignKey(
        Complaint, related_name="events", on_delete=models.CASCADE
    )
    by = models.ForeignKey(User, on_delete=models.PROTECT)
    previous = models.CharField(max_length=30, blank=True)
    status = models.CharField(max_length=30)
    remarks = models.TextField(blank=True)
    created = models.DateTimeField(default=timezone.now)


class Comment(models.Model):
    complaint = models.ForeignKey(
        Complaint, related_name="comments", on_delete=models.CASCADE
    )
    by = models.ForeignKey(User, on_delete=models.PROTECT)
    message = models.TextField()
    created = models.DateTimeField(default=timezone.now)


class Attachment(models.Model):
    complaint = models.ForeignKey(
        Complaint, related_name="images", on_delete=models.CASCADE
    )
    by = models.ForeignKey(User, on_delete=models.PROTECT)
    file = models.ImageField(upload_to="evidence/%Y/%m")
    kind = models.CharField(max_length=15)
    created = models.DateTimeField(default=timezone.now)


class Feedback(models.Model):
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    message = models.TextField(blank=True)
    created = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__range=(1, 5)), name="valid_rating"
            )
        ]


class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE)
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE)
    message = models.CharField(max_length=240)
    read = models.BooleanField(default=False)
    created = models.DateTimeField(default=timezone.now)
    event_key = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "complaint", "event_key"],
                condition=~models.Q(event_key=""),
                name="unique_notification_event",
            )
        ]
        indexes = [
            models.Index(
                fields=["recipient", "read", "created"],
                name="notification_inbox_lookup",
            )
        ]


class AuditLog(models.Model):
    by = models.ForeignKey(User, on_delete=models.PROTECT)
    action = models.CharField(max_length=120)
    entity = models.CharField(max_length=80)
    entity_id = models.PositiveBigIntegerField()
    metadata = models.JSONField(default=dict)
    created = models.DateTimeField(default=timezone.now)

from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient
from . import models as m
from .services import submit, transition, classify, duplicates


class CampusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.dep = m.Department.objects.create(name="Science", code="SC")
        b = m.Building.objects.create(name="Hall", code="H")
        cls.room = m.Location.objects.create(
            building=b, department=cls.dep, floor=1, number="101", name="Lab"
        )
        cls.cat = m.Category.objects.create(
            name="Plumbing", priority="Medium", hours=72
        )

        def person(name, role):
            return m.User.objects.create_user(
                username=name.lower() + "@example.org",
                email=name.lower() + "@example.org",
                password="Example12345",
                first_name=name,
                role=role,
                department=cls.dep,
            )

        cls.student = person("Student", "student")
        cls.other = person("Other", "student")
        cls.admin = person("Admin", "admin")
        cls.staff = person("Staff", "staff")
        cls.second = person("Second", "staff")
        cls.hod = person("Head", "hod")
        cls.c = submit(
            cls.student,
            "Tap leaking",
            "The tap keeps leaking after use.",
            cls.room,
            cls.cat,
        )

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.path = f"/api/complaints/{self.c.pk}/"

    def post(self, user, payload):
        self.client.force_authenticate(user)
        return self.client.post(self.path, payload, format="json")

    def assign(self):
        transition(self.c, self.admin, "Under review")
        transition(self.c, self.admin, "Assigned", staff=self.staff)

    def resolve(self):
        self.assign()
        transition(self.c, self.staff, "In progress")
        transition(self.c, self.staff, "Resolved")

    def test_registration(self):
        res = self.client.post(
            "/api/auth/register/",
            {
                "email": "new@example.org",
                "name": "New",
                "password": "Example12345",
                "role": "admin",
            },
        )
        self.assertEqual(res.data["role"], "student")

    def test_authentication(self):
        r = self.client.post(
            "/api/auth/login/",
            {"email": self.student.email, "password": "Example12345"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            self.client.get("/api/health/").data["user"]["id"], self.student.pk
        )

    def test_login_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(client.post("/api/auth/login/", {}).status_code, 403)

    def test_anonymous(self):
        self.assertEqual(self.client.get(self.path).status_code, 403)

    def test_private_report(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.path).status_code, 404)

    def test_departments(self):
        self.hod.department = None
        self.hod.save()
        self.client.force_authenticate(self.hod)
        self.assertEqual(self.client.get(self.path).status_code, 404)

    def test_student_cannot_manage(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(
            self.client.post(
                "/api/buildings/", {"name": "Test", "code": "T"}
            ).status_code,
            403,
        )

    def test_creation(self):
        self.client.force_authenticate(self.student)
        res = self.client.post(
            "/api/complaints/",
            dict(
                title="Hot outlet",
                description="The outlet feels hot.",
                category=self.cat.pk,
                location=self.room.pk,
            ),
        )
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data["ticket"].startswith("CF-"))

    def test_bad_title(self):
        self.client.force_authenticate(self.student)
        res = self.client.post(
            "/api/complaints/",
            dict(
                title="X",
                description="short",
                category=self.cat.pk,
                location=self.room.pk,
            ),
        )
        self.assertEqual(res.status_code, 400)

    def test_priority(self):
        self.assertEqual(classify(self.cat, "Exposed electrical wiring"), "Critical")

    def test_sla(self):
        self.assertEqual(self.c.deadline - self.c.created, timedelta(hours=72))

    def test_duplicate(self):
        self.assertEqual(
            duplicates(self.room, self.cat, self.c.title + " " + self.c.description),
            [self.c],
        )

    def test_assignment(self):
        self.assign()
        self.assertEqual(self.c.assignments.get().staff, self.staff)

    def test_invalid_transition(self):
        self.assertEqual(
            self.post(
                self.admin,
                {"op": "transition", "target": "Assigned", "staff": self.staff.pk},
            ).status_code,
            400,
        )
        self.assertFalse(self.c.assignments.exists())

    def test_reassignment(self):
        self.assign()
        transition(self.c, self.admin, "Assigned", staff=self.second)
        self.assertEqual(
            self.post(
                self.staff, {"op": "transition", "target": "In progress"}
            ).status_code,
            403,
        )
        self.assertEqual(self.c.assignments.filter(ended=None).count(), 1)

    def test_verification(self):
        self.resolve()
        self.assertEqual(
            self.post(
                self.student, {"op": "transition", "target": "Closed", "rating": 5}
            ).data["status"],
            "Closed",
        )
        self.assertEqual(self.c.feedback.rating, 5)

    def test_reopen(self):
        self.resolve()
        self.assertEqual(
            self.post(
                self.student,
                {"op": "transition", "target": "Reopened", "remarks": "Still leaking"},
            ).data["status"],
            "Reopened",
        )
        self.assertEqual(
            self.post(
                self.admin, {"op": "transition", "target": "Under review"}
            ).status_code,
            200,
        )

    def test_notifications(self):
        self.resolve()
        self.client.force_authenticate(self.student)
        self.assertGreater(self.client.get("/api/notifications/").data["unread"], 1)
        self.assertEqual(self.client.post("/api/notifications/", {}).data["unread"], 0)

    def test_analytics(self):
        self.resolve()
        self.client.force_authenticate(self.admin)
        d = self.client.get("/api/analytics/").data
        self.assertEqual((d["total"], d["resolved"], d["active"]), (1, 1, 0))

    def test_evidence(self):
        self.assign()
        transition(self.c, self.staff, "In progress")
        buf = BytesIO()
        Image.new("RGB", (4, 4)).save(buf, "PNG")
        self.client.force_authenticate(self.staff)
        with TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            result = self.client.post(
                self.path,
                {
                    "op": "transition",
                    "target": "Resolved",
                    "images": SimpleUploadedFile(
                        "after.png", buf.getvalue(), content_type="image/png"
                    ),
                },
            )
            self.assertEqual(result.status_code, 200)
            image = result.data["images"][0]["id"]
            self.client.force_authenticate(self.other)
            self.assertEqual(self.client.get(f"/api/images/{image}/").status_code, 404)

    def test_bad_attachment_rollback(self):
        self.assign()
        transition(self.c, self.staff, "In progress")
        self.client.force_authenticate(self.staff)
        result = self.client.post(
            self.path,
            {
                "op": "transition",
                "target": "Resolved",
                "images": SimpleUploadedFile("bad.png", b"invalid"),
            },
        )
        self.assertEqual(result.status_code, 400)
        self.c.refresh_from_db()
        self.assertEqual(self.c.status, "In progress")

    def test_rejection_reason(self):
        transition(self.c, self.admin, "Under review")
        self.assertEqual(
            self.post(
                self.admin, {"op": "transition", "target": "Rejected"}
            ).status_code,
            400,
        )

    def test_report_export(self):
        self.client.force_authenticate(self.hod)
        self.assertContains(self.client.get("/api/reports/"), self.c.ticket)

    def test_no_demo_in_production(self):
        from django.core.management import call_command

        with override_settings(DEMO=False):
            call_command("seed_demo")
        self.assertFalse(m.User.objects.filter(email="admin@campusfix.demo").exists())

    def test_malformed_inputs_are_validation_errors(self):
        self.client.force_authenticate(self.student)
        for payload in [
            {"title": None, "description": [], "category": "bad", "location": {}},
            {
                "title": "A valid title",
                "description": "A detailed report",
                "category": self.cat.pk,
                "location": "bad",
            },
            {
                "title": "A valid title",
                "description": "A detailed report",
                "category": self.cat.pk,
                "location": self.room.pk,
                "department": 999,
            },
        ]:
            for endpoint in ["/api/complaints/", "/api/complaints/preview/"]:
                with self.subTest(endpoint=endpoint, payload=payload):
                    self.assertEqual(
                        self.client.post(endpoint, payload, format="json").status_code,
                        400,
                    )
        self.assertEqual(
            self.client.post(
                self.path, {"op": "comment", "remarks": None}, format="json"
            ).status_code,
            400,
        )
        self.assertEqual(m.Complaint.objects.count(), 1)

    def test_query_validation(self):
        self.client.force_authenticate(self.admin)
        for query in [
            "page=abc",
            "page=999999999999999999999",
            "from=not-a-date",
            "from=2026-12-31&to=2026-01-01",
            "status=invalid",
        ]:
            with self.subTest(query=query):
                self.assertEqual(
                    self.client.get("/api/complaints/?" + query).status_code, 400
                )

    def test_case_insensitive_duplicate_registration(self):
        r = self.client.post(
            "/api/auth/register/",
            {
                "email": self.student.email.upper(),
                "name": "Duplicate",
                "password": "Example12345",
            },
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(
            m.User.objects.filter(email__iexact=self.student.email).count(), 1
        )

    def test_strong_password_validation(self):
        for password in ["123456789012", "password123", "short"]:
            self.assertEqual(
                self.client.post(
                    "/api/auth/register/",
                    {"name": "Test", "email": "new@example.edu", "password": password},
                ).status_code,
                400,
            )

    def test_credential_rate_limit(self):
        from .throttles import CredentialThrottle

        with override_settings(
            REST_FRAMEWORK={
                **__import__(
                    "django.conf", fromlist=["settings"]
                ).settings.REST_FRAMEWORK,
                "DEFAULT_THROTTLE_RATES": {"credentials": "2/min"},
            }
        ):
            # The throttle reads the configured rate when instantiated.
            from unittest.mock import patch

            with patch.object(
                CredentialThrottle, "THROTTLE_RATES", {"credentials": "2/min"}
            ):
                for _ in range(2):
                    self.assertEqual(
                        self.client.post(
                            "/api/auth/login/",
                            {"email": "absent@example.edu", "password": "wrong"},
                        ).status_code,
                        400,
                    )
                response = self.client.post(
                    "/api/auth/login/",
                    {"email": "absent@example.edu", "password": "wrong"},
                )
                self.assertEqual(response.status_code, 429)
                self.assertIn("Retry-After", response)

    def test_staff_must_be_available(self):
        transition(self.c, self.admin, "Under review")
        self.staff.available = False
        self.staff.save()
        response = self.post(
            self.admin,
            {"op": "transition", "target": "Assigned", "staff": self.staff.pk},
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.c.assignments.exists())

    def test_follow_duplicate_notifies_without_private_access(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            "/api/complaints/preview/",
            {
                "title": self.c.title,
                "description": self.c.description,
                "category": self.cat.pk,
                "location": self.room.pk,
                "follow": str(self.c.pk),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.c.followers.filter(pk=self.other.pk).exists())
        self.assertEqual(self.client.get(self.path).status_code, 404)
        transition(self.c, self.admin, "Under review")
        self.assertTrue(
            m.Notification.objects.filter(
                recipient=self.other, message__contains="Under review"
            ).exists()
        )

    def test_deadline_alerts_are_automatic_and_idempotent(self):
        from .services import monitor_deadlines

        self.assign()
        self.c.refresh_from_db()
        now = m.timezone.now()
        self.c.deadline = now + timedelta(hours=1)
        self.c.save()
        self.assertEqual(
            monitor_deadlines(now), 3
        )  # Administrator, department head, assignee.
        self.assertEqual(monitor_deadlines(now), 0)
        self.assertEqual(monitor_deadlines(now + timedelta(hours=2)), 3)
        self.assertEqual(monitor_deadlines(now + timedelta(hours=2)), 0)
        transition(self.c, self.staff, "In progress")
        transition(self.c, self.staff, "Resolved")
        self.assertEqual(monitor_deadlines(now + timedelta(days=2)), 0)

    def test_unassigned_overdue_reports_alert_department_leaders(self):
        self.c.created = m.timezone.now() - timedelta(hours=2)
        self.c.deadline = self.c.created + timedelta(hours=1)
        self.c.save()
        self.client.force_authenticate(self.hod)
        self.client.get("/api/notifications/")
        self.assertTrue(
            m.Notification.objects.filter(
                recipient=self.hod, event_key__startswith="sla:"
            ).exists()
        )
        self.assertTrue(
            m.Notification.objects.filter(
                recipient=self.admin, event_key__startswith="sla:"
            ).exists()
        )

    def test_notification_ownership(self):
        notice = m.Notification.objects.filter(recipient=self.student).first()
        self.client.force_authenticate(self.other)
        self.assertEqual(
            self.client.post("/api/notifications/", {"id": notice.pk}).status_code, 404
        )
        notice.refresh_from_db()
        self.assertFalse(notice.read)

    def test_hod_scopes_lists_analytics_and_export(self):
        dep = m.Department.objects.create(name="Other department", code="OT")
        room = m.Location.objects.create(
            building=self.room.building,
            department=dep,
            floor=1,
            number="102",
            name="Other lab",
        )
        other = submit(
            self.other,
            "Other lab problem",
            "This issue is in another department.",
            room,
            self.cat,
        )
        self.client.force_authenticate(self.hod)
        self.assertEqual(self.client.get("/api/complaints/").data["count"], 1)
        self.assertEqual(self.client.get("/api/analytics/").data["total"], 1)
        self.assertNotContains(self.client.get("/api/reports/"), other.ticket)
        self.assertEqual(
            self.client.get(f"/api/complaints/{other.pk}/").status_code, 404
        )

    def test_directory_account_permissions_and_protection(self):
        for user in [self.student, self.staff, self.hod]:
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get("/api/users/").status_code, 403)
            self.assertEqual(self.client.get("/api/audit/").status_code, 403)
            self.assertEqual(
                self.client.delete(f"/api/categories/{self.cat.pk}/").status_code, 403
            )
        self.client.force_authenticate(self.admin)
        self.assertEqual(
            self.client.delete(f"/api/categories/{self.cat.pk}/").status_code, 400
        )
        self.assertEqual(
            self.client.patch(
                f"/api/users/{self.admin.pk}/", {"is_active": False}, format="json"
            ).status_code,
            400,
        )

    def test_category_sla_validation(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(
            self.client.post(
                "/api/categories/", {"name": "Test", "priority": "Low", "hours": 0}
            ).status_code,
            400,
        )

    def test_database_constraints(self):
        for update in [
            {"priority": "Unknown"},
            {"status": "Unknown"},
            {"deadline": self.c.created - timedelta(seconds=1)},
        ]:
            with self.subTest(update=update), self.assertRaises(
                IntegrityError
            ), transaction.atomic():
                m.Complaint.objects.filter(pk=self.c.pk).update(**update)
        with self.assertRaises(IntegrityError), transaction.atomic():
            m.User.objects.create_user(
                username="unique",
                email=self.student.email.upper(),
                password="Example12345",
            )

    def test_public_statistics_are_live_and_anonymous(self):
        response = self.client.get("/api/campus/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["active"], 1)
        self.assertNotIn("rows", response.data)
        self.resolve()
        self.assertEqual(self.client.get("/api/campus/").data["active"], 0)

    def test_profile_and_password_session_persistence(self):
        self.client.post(
            "/api/auth/login/",
            {"email": self.student.email, "password": "Example12345"},
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/profile/", {"name": "", "notifications_enabled": "invalid"}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/password/",
                {"current": "wrong", "password": "UpdatedCampus123"},
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/password/",
                {"current": "Example12345", "password": "UpdatedCampus123"},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/health/").data["user"]["id"], self.student.pk
        )
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password("UpdatedCampus123"))

    @override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:5173"])
    def test_cors_uses_exact_allowlist(self):
        allowed = self.client.options(
            "/api/complaints/",
            HTTP_ORIGIN="http://localhost:5173",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertEqual(
            allowed["Access-Control-Allow-Origin"], "http://localhost:5173"
        )
        self.assertEqual(allowed["Access-Control-Allow-Credentials"], "true")
        denied = self.client.options(
            "/api/complaints/",
            HTTP_ORIGIN="https://untrusted.example",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
        )
        self.assertNotIn("Access-Control-Allow-Origin", denied)

    def test_comment_and_priority_notify_and_audit(self):
        self.assertEqual(
            self.post(
                self.admin,
                {"op": "priority", "priority": "Critical", "remarks": "Safety concern"},
            ).status_code,
            200,
        )
        self.c.refresh_from_db()
        self.assertEqual(self.c.deadline, self.c.created + timedelta(hours=4))
        self.assertTrue(
            self.c.events.filter(remarks__contains="Safety concern").exists()
        )
        self.assertEqual(
            self.post(
                self.student, {"op": "comment", "remarks": "The room is open."}
            ).status_code,
            200,
        )
        self.assertTrue(
            m.Notification.objects.filter(
                recipient=self.admin, message__contains="New comment"
            ).exists()
        )

    def test_recurring_issues_keep_distinct_rooms_separate(self):
        b = m.Building.objects.create(name="Another hall", code="AH")
        room = m.Location.objects.create(
            building=b,
            department=self.dep,
            floor=1,
            number=self.room.number,
            name=self.room.name,
        )
        submit(
            self.student,
            "Another problem",
            "A problem in a distinct building.",
            room,
            self.cat,
        )
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/analytics/").data["recurring"], [])

    def test_reassignment_does_not_inflate_staff_analytics(self):
        self.assign()
        transition(self.c, self.admin, "Assigned", staff=self.second)
        transition(self.c, self.admin, "Assigned", staff=self.staff)
        self.client.force_authenticate(self.staff)
        response = self.client.get("/api/analytics/")
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["statuses"], [{"name": "Assigned", "value": 1}])
        self.assertEqual(response.data["recurring"], [])

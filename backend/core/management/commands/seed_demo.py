from datetime import timedelta
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction
from core import models as m
from core.services import submit, transition

CATEGORIES = [
    (
        "Electrical",
        "Critical",
        "Exposed wiring beside the switchboard",
        "The insulation has split beside the main light switch. Please isolate the circuit and replace the damaged cover.",
    ),
    (
        "Plumbing",
        "High",
        "Water leaking beneath the sink",
        "Water collects under the wash basin during the afternoon. The joint needs resealing before the next practical session.",
    ),
    (
        "Connectivity",
        "Medium",
        "Wi-Fi drops during lectures",
        "The wireless signal drops when several devices connect. Students cannot access the course portal during class.",
    ),
    (
        "AV equipment",
        "Medium",
        "Projector loses the HDMI signal",
        "The projector intermittently displays a blank screen with two different laptops. Please inspect the ceiling cable.",
    ),
    (
        "Furniture",
        "Low",
        "Loose joint on a classroom desk",
        "The right leg moves when the desk is used. The desk has been set aside near the entrance.",
    ),
    (
        "Lab equipment",
        "High",
        "Bench power supply fails to start",
        "The bench supply switches off under normal load. The practical group has moved to another workstation.",
    ),
    (
        "Sanitation",
        "Medium",
        "Dispenser requires servicing",
        "The wall-mounted soap dispenser leaks after each refill and the floor needs cleaning.",
    ),
    (
        "Ventilation",
        "Medium",
        "Ceiling fan makes a grinding noise",
        "The fan above the middle row vibrates at normal speed. It has been switched off for inspection.",
    ),
]


class Command(BaseCommand):
    help = "Create the development demonstration campus once"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if not settings.DEMO:
            return self.stdout.write("Demo mode disabled.")
        if m.User.objects.filter(email="admin@campusfix.demo").exists():
            return self.stdout.write("Demo already installed.")
        deps = [
            m.Department.objects.create(name=n, code=c)
            for n, c in zip(
                [
                    "Computer Science",
                    "Electrical Engineering",
                    "Mechanical Engineering",
                    "Civil Engineering",
                    "Applied Sciences",
                    "Humanities",
                ],
                ["CS", "EE", "ME", "CE", "AS", "HU"],
            )
        ]
        buildings = [
            m.Building.objects.create(name=n, code=f"B{i+1}")
            for i, n in enumerate(
                [
                    "North Academic Hall",
                    "Science Centre",
                    "Engineering Block",
                    "Central Library",
                    "Innovation Hub",
                ]
            )
        ]
        rooms = [
            m.Location.objects.create(
                department=d,
                building=b,
                floor=i // 2,
                number=f"{i//2+1}0{i%2+1}",
                name=[
                    "Seminar room",
                    "Teaching lab",
                    "Lecture theatre",
                    "Design studio",
                    "Research lab",
                    "Reading room",
                ][i],
            )
            for b in buildings
            for i, d in enumerate(deps)
        ]
        from core.services import HOURS

        cats = [
            m.Category.objects.create(name=n, priority=p, hours=HOURS[p])
            for n, p, _, _ in CATEGORIES
        ]
        hashed = make_password("CampusFix@123")

        def user(prefix, name, role, i=0):
            email = prefix + "@campusfix.demo"
            return m.User.objects.create(
                username=email,
                email=email,
                password=hashed,
                first_name=name,
                role=role,
                department=deps[i % 6],
                is_staff=role == "admin",
                is_superuser=role == "admin",
                specialization=cats[i % 8].name if role == "staff" else "",
            )

        admin = user("admin", "Ananya Rao", "admin")
        students = [
            user("student" + (str(i) if i else ""), name, "student", i)
            for i, name in enumerate(
                "Aditi Meera Kavya Rohan Arjun Ishaan Priya Nisha Kabir Tara Neha Aarav Isha Anika Vivek Mira Anil Diya Riya Amar".split()
            )
        ]
        staff = [
            user("staff" + (str(i) if i else ""), name, "staff", i)
            for i, name in enumerate(
                [
                    "Ravi Kumar",
                    "Salma Ali",
                    "Dev Patel",
                    "Maya Das",
                    "Joseph Paul",
                    "Asha Nair",
                    "Hari Menon",
                    "Pooja Shah",
                ]
            )
        ]
        for i, d in enumerate(deps):
            user(
                "hod" + (str(i) if i else ""),
                ["Dr Sen", "Dr Iyer", "Dr Bose", "Dr Singh", "Dr Roy", "Dr Rao"][i],
                "hod",
                i,
            )
        now = m.timezone.now()
        for i in range(120):
            j = i % 8
            stage = (i // 8 + j) % 9
            start = now - timedelta(days=i, hours=8)
            c = submit(
                students[i % 20],
                CATEGORIES[j][2],
                CATEGORIES[j][3],
                rooms[(i % 24) % 30],
                cats[j],
                start,
            )
            steps = [
                ("Under review", admin),
                ("Assigned", admin),
                ("In progress", staff[j]),
                ("Resolved", staff[j]),
                ("Closed", students[i % 20]),
            ]
            if stage == 6:
                steps[-1] = ("Reopened", students[i % 20])
            if stage == 7:
                steps = [steps[0], ("Rejected", admin)]
            for k, (target, actor) in enumerate(steps[: min(stage, 5)]):
                note = {
                    "Rejected": "Duplicate confirmed during inspection.",
                    "Reopened": "The issue returned after the repair.",
                    "Resolved": "Repair completed and tested.",
                    "Closed": "The room is ready to use again.",
                }.get(target, "")
                transition(
                    c,
                    actor,
                    target,
                    note,
                    staff[j],
                    4 + i % 2,
                    start + timedelta(hours=k + 1),
                )
            if i % 3 == 0:
                m.Comment.objects.create(
                    complaint=c,
                    by=students[i % 20],
                    message="The room is available for inspection after the morning session.",
                    created=start + timedelta(minutes=20),
                )
        self.stdout.write("Installed 120 campus reports.")

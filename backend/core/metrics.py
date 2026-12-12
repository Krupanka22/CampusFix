from django.db.models import Count, Avg, F, Q
from django.db.models.functions import TruncMonth
from .models import Assignment


def service_metrics(rows):
    workload = (
        Assignment.objects.filter(complaint__in=rows)
        .values("staff_id", name=F("staff__first_name"))
        .annotate(
            value=Count("id", filter=Q(ended=None)),
            completed=Count(
                "id",
                filter=Q(
                    ended=F("complaint__resolved"), complaint__resolved__isnull=False
                ),
            ),
        )
        .order_by("-value")
    )
    by_month = (
        rows.filter(resolved__isnull=False)
        .annotate(month=TruncMonth("resolved"))
        .values("month")
        .annotate(elapsed=Avg(F("resolved") - F("created")))
        .order_by("month")
    )
    matrix = (
        rows.values(building=F("location__building__name"), issue=F("category__name"))
        .annotate(value=Count("id"))
        .order_by("building", "issue")
    )
    return {
        "workload": list(workload),
        "resolutionTrend": [
            {"name": v["month"], "value": round(v["elapsed"].total_seconds() / 3600, 1)}
            for v in by_month
        ],
        "matrix": list(matrix),
    }

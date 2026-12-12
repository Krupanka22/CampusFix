from django.contrib import admin
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core import views as v

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/profile/image/", v.avatar),
    path("api/auth/<str:op>/", v.auth),
    path("api/complaints/<int:pk>/", v.detail),
    path("api/images/<int:pk>/", v.image),
]
for name, view in [
    ("health", v.health),
    ("campus", v.campus_stats),
    ("catalog", v.catalog),
    ("complaints", v.complaints),
    ("complaints/preview", v.preview),
    ("analytics", v.analytics),
    ("reports", v.report),
    ("notifications", v.notifications),
    ("audit", v.audit),
]:
    urlpatterns.append(path("api/" + name + "/", view))

from rest_framework.routers import SimpleRouter
from core import resources as resources, models as models

router = SimpleRouter()
router.register("api/users", resources.Users)
for route, model in [
    ("departments", models.Department),
    ("buildings", models.Building),
    ("locations", models.Location),
    ("categories", models.Category),
]:
    router.register("api/" + route, resources.directory(model))
for route, model, fields in [
    (
        "assignments",
        models.Assignment,
        ["id", "complaint", "staff", "by", "created", "ended"],
    ),
    ("comments", models.Comment, ["id", "complaint", "by", "message", "created"]),
    ("feedback", models.Feedback, ["id", "complaint", "rating", "message", "created"]),
]:
    router.register("api/" + route, resources.related(model, fields), basename=route)
urlpatterns += router.urls

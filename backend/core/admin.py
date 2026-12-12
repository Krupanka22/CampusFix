from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from . import models as m


@admin.register(m.User)
class CampusUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "Campus",
            {
                "fields": (
                    "role",
                    "department",
                    "available",
                    "specialization",
                    "phone",
                    "notifications_enabled",
                )
            },
        ),
    )


for model in [m.Department, m.Building, m.Location, m.Category]:
    admin.site.register(model)

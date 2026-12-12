from django.db import transaction
from rest_framework import serializers, viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from drf_spectacular.utils import extend_schema, OpenApiTypes
from . import models as m
from .services import scope
from .serializers import strong_password


class CampusAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "admin"


class CampusDirectory(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.method in permissions.SAFE_METHODS or request.user.role == "admin"
        )


def directory(model):
    class DirectorySerializer(serializers.ModelSerializer):
        def validate(self, attrs):
            if model == m.Category and attrs.get("hours", 1) < 1:
                raise serializers.ValidationError({"hours": "Enter at least one hour."})
            return attrs

        class Meta:
            fields = "__all__"

    DirectorySerializer.Meta.model = model
    DirectorySerializer.__name__ = model.__name__ + "Serializer"

    class DirectoryView(viewsets.ModelViewSet):
        serializer_class = DirectorySerializer
        queryset = model.objects.all().order_by("pk")
        permission_classes = [CampusDirectory]

        @transaction.atomic
        def perform_create(self, serializer):
            obj = serializer.save()
            m.AuditLog.objects.create(
                by=self.request.user,
                action="Created",
                entity=model.__name__,
                entity_id=obj.pk,
            )

        @transaction.atomic
        def perform_update(self, serializer):
            obj = serializer.save()
            m.AuditLog.objects.create(
                by=self.request.user,
                action="Updated",
                entity=model.__name__,
                entity_id=obj.pk,
            )

        @transaction.atomic
        def perform_destroy(self, instance):
            from django.db.models.deletion import ProtectedError

            try:
                pk = instance.pk
                instance.delete()
                m.AuditLog.objects.create(
                    by=self.request.user,
                    action="Deleted",
                    entity=model.__name__,
                    entity_id=pk,
                )
            except ProtectedError:
                raise serializers.ValidationError("This record is in use.")

    return DirectoryView


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=10, required=False)

    def validate_email(self, value):
        value = value.strip().lower()
        existing = m.User.objects.filter(email__iexact=value)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def validate_password(self, value):
        return strong_password(value)

    class Meta:
        model = m.User
        fields = [
            "id",
            "email",
            "first_name",
            "role",
            "department",
            "specialization",
            "available",
            "is_active",
            "password",
        ]

    def validate(self, attrs):
        if not self.instance and not attrs.get("password"):
            raise serializers.ValidationError("Enter a password.")
        if not attrs.get(
            "first_name", self.instance.first_name if self.instance else ""
        ).strip():
            raise serializers.ValidationError({"first_name": "Enter a full name."})
        role = attrs.get("role", self.instance.role if self.instance else "student")
        department = attrs.get(
            "department", self.instance.department if self.instance else None
        )
        if role == "hod" and department is None:
            raise serializers.ValidationError(
                {"department": "Assign a department to the department head."}
            )
        if self.instance == self.context["request"].user and (
            attrs.get("role", "admin") != "admin" or not attrs.get("is_active", True)
        ):
            raise serializers.ValidationError(
                "Keep your current administrator account active."
            )
        return attrs

    @transaction.atomic
    def create(self, data):
        data["email"] = data["email"].lower()
        return m.User.objects.create_user(username=data["email"], **data)

    @transaction.atomic
    def update(self, obj, data):
        password = data.pop("password", None)
        if password:
            obj.set_password(password)
        if "email" in data:
            data["email"] = data["email"].lower()
            obj.username = data["email"]
        if data.get("role", obj.role) != "admin":
            obj.is_staff = obj.is_superuser = False
        return super().update(obj, data)


class Users(viewsets.ModelViewSet):
    permission_classes = [CampusAdmin]
    serializer_class = UserSerializer
    queryset = m.User.objects.order_by("pk")
    http_method_names = ["get", "post", "patch", "put", "head", "options"]

    @transaction.atomic
    def perform_create(self, serializer):
        obj = serializer.save()
        m.AuditLog.objects.create(
            by=self.request.user,
            action="Account created",
            entity="User",
            entity_id=obj.pk,
        )

    @transaction.atomic
    def perform_update(self, serializer):
        obj = serializer.save()
        m.AuditLog.objects.create(
            by=self.request.user,
            action="Account updated",
            entity="User",
            entity_id=obj.pk,
        )


def related(model, fields):
    class RelatedSerializer(serializers.ModelSerializer):
        class Meta:
            pass

    RelatedSerializer.Meta.model = model
    RelatedSerializer.Meta.fields = fields
    RelatedSerializer.__name__ = model.__name__ + "Serializer"

    class RelatedView(viewsets.ReadOnlyModelViewSet):
        serializer_class = RelatedSerializer

        def get_queryset(self):
            return model.objects.filter(
                complaint__in=scope(self.request.user)
            ).order_by("-pk")

    return RelatedView

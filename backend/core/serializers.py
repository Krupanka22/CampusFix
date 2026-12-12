"""Validated inputs shared by the session and complaint endpoints."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from . import models as m


class Credentials(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False)

    def validate_email(self, value):
        return value.strip().lower()


def strong_password(value):
    try:
        validate_password(value)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.messages)
    return value


class Registration(Credentials):
    name = serializers.CharField(max_length=150)

    def validate_password(self, value):
        return strong_password(value)


class ProfileInput(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False)
    phone = serializers.RegexField(
        r"^[0-9+() .\-]*$", max_length=24, allow_blank=True, required=False
    )
    notifications_enabled = serializers.BooleanField(required=False)


class PasswordInput(serializers.Serializer):
    current = serializers.CharField(max_length=128, trim_whitespace=False)
    password = serializers.CharField(max_length=128, trim_whitespace=False)

    def validate_password(self, value):
        return strong_password(value)


class ReportInput(serializers.Serializer):
    title = serializers.CharField(min_length=3, max_length=150)
    description = serializers.CharField(min_length=10, max_length=8000)
    category = serializers.PrimaryKeyRelatedField(queryset=m.Category.objects.all())
    location = serializers.PrimaryKeyRelatedField(queryset=m.Location.objects.all())
    department = serializers.IntegerField(required=False)
    building = serializers.IntegerField(required=False)
    floor = serializers.IntegerField(required=False)

    def validate(self, data):
        location = data["location"]
        for field, actual in [
            ("department", location.department_id),
            ("building", location.building_id),
            ("floor", location.floor),
        ]:
            if field in data and data[field] != actual:
                raise serializers.ValidationError(
                    {field: "Does not match the selected room."}
                )
        return data


class PreviewInput(ReportInput):
    follow = serializers.IntegerField(min_value=1, required=False)


class ActionInput(serializers.Serializer):
    op = serializers.ChoiceField(
        choices=["transition", "priority", "comment", "escalate"]
    )
    target = serializers.ChoiceField(
        choices=m.STATES, required=False, allow_blank=True, default=""
    )
    staff = serializers.PrimaryKeyRelatedField(
        queryset=m.User.objects.all(), allow_null=True, required=False
    )
    remarks = serializers.CharField(max_length=4000, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=m.PRIORITIES, required=False)
    rating = serializers.IntegerField(min_value=1, max_value=5, required=False)


class NotificationInput(serializers.Serializer):
    id = serializers.IntegerField(min_value=1, required=False)


class FilterInput(serializers.Serializer):
    search = serializers.CharField(max_length=250, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=m.STATES, required=False, allow_blank=True)
    priority = serializers.ChoiceField(
        choices=m.PRIORITIES, required=False, allow_blank=True
    )
    category = serializers.CharField(max_length=80, required=False, allow_blank=True)
    department = serializers.CharField(max_length=100, required=False, allow_blank=True)
    sort = serializers.ChoiceField(
        choices=["", "oldest", "deadline", "title"], required=False
    )
    page = serializers.IntegerField(min_value=1, max_value=1000000, required=False)
    from_date = serializers.DateField(required=False)
    to_date = serializers.DateField(required=False)

    def validate(self, data):
        if (
            data.get("from_date")
            and data.get("to_date")
            and data["from_date"] > data["to_date"]
        ):
            raise serializers.ValidationError(
                "The start date must precede the end date."
            )
        return data


def validated(serializer, data):
    value = serializer(data=data)
    value.is_valid(raise_exception=True)
    return value.validated_data

import logging
from django.db import IntegrityError, OperationalError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        return response
    if isinstance(exc, IntegrityError):
        return Response(
            {
                "detail": "This change conflicts with existing campus data. Refresh and try again."
            },
            status=409,
        )
    if isinstance(exc, OperationalError):
        logging.getLogger(__name__).exception("CampusFix database operation failed")
        return Response(
            {"detail": "The database is temporarily unavailable. Please try again."},
            status=503,
            headers={"Retry-After": "2"},
        )
    return None

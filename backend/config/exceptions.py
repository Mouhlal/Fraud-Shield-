import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("fraudshield")


def custom_exception_handler(exc, context):
    """Centralized DRF exception handler preserving clean, consistent error payloads."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        return Response(
            {"detail": "Validation error.", "errors": detail},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, IntegrityError):
        logger.warning("Database integrity violation in %s: %s", context.get("view"), exc)
        return Response(
            {"detail": "Database constraint violation."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = drf_exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled server exception in %s", context.get("view"), exc_info=exc)
        return Response(
            {"detail": "An unexpected internal server error occurred."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response

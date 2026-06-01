import json
import logging
import os
import threading
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

REQUEST_LOGGING_CONTEXT = threading.local()


def set_request_logging_context(context: Dict[str, Any]) -> None:
    REQUEST_LOGGING_CONTEXT.data = context


def get_request_logging_context() -> Dict[str, Any]:
    return getattr(REQUEST_LOGGING_CONTEXT, "data", {})


def clear_request_logging_context() -> None:
    if hasattr(REQUEST_LOGGING_CONTEXT, "data"):
        del REQUEST_LOGGING_CONTEXT.data


def parse_sentry_trace_header(header: Optional[str]) -> Optional[str]:
    if not header:
        return None

    parts = header.split("-")
    return parts[0] if parts else None


class RequestLoggingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        context = get_request_logging_context()
        record.request_id = context.get("request_id")
        record.trace_id = context.get("trace_id")
        record.service = context.get("service")
        record.environment = context.get("environment")
        record.request_method = context.get("request_method")
        record.request_path = context.get("request_path")
        return True


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        record_dict = {
            "timestamp": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": getattr(record, "service", None),
            "environment": getattr(record, "environment", None),
            "request_id": getattr(record, "request_id", None),
            "trace_id": getattr(record, "trace_id", None),
            "request_method": getattr(record, "request_method", None),
            "request_path": getattr(record, "request_path", None),
            "module": record.module,
            "pathname": record.pathname,
            "lineno": record.lineno,
        }

        if record.exc_info:
            record_dict["exception"] = self.formatException(record.exc_info)

        return json.dumps({k: v for k, v in record_dict.items() if v is not None}, ensure_ascii=False)


class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.environment = os.environ.get("DJANGO_CONFIGURATION", "local").lower()
        self.service = os.environ.get("DJANGO_SERVICE_NAME", "owasp-nest")

    def __call__(self, request):
        request_id = (
            request.META.get("HTTP_X_REQUEST_ID")
            or request.META.get("HTTP_X_CORRELATION_ID")
            or uuid.uuid4().hex
        )
        trace_id = parse_sentry_trace_header(request.META.get("HTTP_SENTRY_TRACE"))

        set_request_logging_context(
            {
                "request_id": request_id,
                "trace_id": trace_id,
                "service": self.service,
                "environment": self.environment,
                "request_method": request.method,
                "request_path": request.path,
            }
        )

        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request_id
            if trace_id:
                response["X-Trace-ID"] = trace_id
            return response
        finally:
            clear_request_logging_context()

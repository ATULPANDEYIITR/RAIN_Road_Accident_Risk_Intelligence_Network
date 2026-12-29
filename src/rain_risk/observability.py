"""Small, dependency-free helpers for safe HTTP observability."""

import re
from uuid import uuid4

_REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}\Z")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
}


def resolve_request_id(candidate: str | None) -> str:
    """Accept a bounded printable request ID or generate a UUID.

    Client-provided values are never reflected unless they match the strict
    allow-list, preventing control characters and unbounded log/header values.
    """
    if candidate and _REQUEST_ID_PATTERN.fullmatch(candidate):
        return candidate
    return uuid4().hex


def apply_security_headers(response) -> None:
    """Apply conservative headers that do not interfere with the Swagger UI."""
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)

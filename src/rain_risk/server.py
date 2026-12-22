"""Environment-configured ASGI server entry point."""

import os

import uvicorn


def main() -> None:
    host = os.getenv("RAIN_HOST", "127.0.0.1")
    raw_port = os.getenv("RAIN_PORT", "8000")
    log_level = os.getenv("RAIN_LOG_LEVEL", "INFO").lower()
    allowed_log_levels = {"critical", "error", "warning", "info", "debug", "trace"}
    if log_level not in allowed_log_levels:
        log_level = "info"

    try:
        port = int(raw_port)
    except ValueError as exc:
        raise SystemExit("RAIN_PORT must be an integer between 1 and 65535") from exc
    if not 1 <= port <= 65535:
        raise SystemExit("RAIN_PORT must be an integer between 1 and 65535")

    uvicorn.run("rain_risk.api:app", host=host, port=port, log_level=log_level)

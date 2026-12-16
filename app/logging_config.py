import logging
import re

import structlog

SENSITIVE_KEYS = {
    "email",
    "phone",
    "password",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "ssn",
    "authorization",
}

EMAIL_RE = re.compile(
    r"([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*"
    r"(@[A-Za-z0-9.-]+\.[A-Za-z]{2,})"
)

PHONE_RE = re.compile(r"(?<!\d)\+?\d[\d ()-]{7,}\d(?!\d)")


def mask_value(value: str) -> str:
    value = EMAIL_RE.sub(r"\1***\2", value)
    value = PHONE_RE.sub("***", value)
    return value


def mask_sensitive(_, __, event_dict):
    def scrub(value, key=""):
        if key.lower() in SENSITIVE_KEYS:
            return "***REDACTED***"

        if isinstance(value, dict):
            return {k: scrub(v, k) for k, v in value.items()}

        if isinstance(value, list):
            return [scrub(item) for item in value]

        if isinstance(value, str):
            return mask_value(value)

        return value

    return {key: scrub(value, key) for key, value in event_dict.items()}


def configure_logging(level: str = "INFO"):
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(
                fmt="iso",
                utc=True,
            ),
            mask_sensitive,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


log = structlog.get_logger()

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def configure_logging(environment: str) -> None:
    level = logging.INFO if environment != "dev" else logging.DEBUG
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=level)

    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(**ctx: Any) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger().bind(**ctx)


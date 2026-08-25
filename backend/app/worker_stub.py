"""Placeholder worker entrypoint.

The job/queue framework is deferred beyond P0. This stub lets the ``worker`` compose service
boot from the same image as the API and stay alive, so the two-deployables topology
(api + worker) is exercised now without pulling job infrastructure into P0.
"""

from __future__ import annotations

import time

from app.platform.config import get_settings
from app.platform.logging import configure_logging, get_logger

_HEARTBEAT_SECONDS = 60


def main() -> None:
    settings = get_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)
    logger = get_logger("app.worker")
    logger.info("worker_stub_started", note="job framework deferred beyond P0")
    while True:  # pragma: no cover - long-running loop
        time.sleep(_HEARTBEAT_SECONDS)
        logger.debug("worker_stub_heartbeat")


if __name__ == "__main__":
    main()

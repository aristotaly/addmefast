from __future__ import annotations

import uvicorn

from shopassist.api.app import app
from shopassist.core.settings import settings


def run() -> None:
    uvicorn.run(
        "shopassist.api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.environment == "dev",
        log_level="info",
    )


if __name__ == "__main__":
    run()


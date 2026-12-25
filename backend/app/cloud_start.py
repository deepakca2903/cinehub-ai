"""Wait for the cloud database before starting the website."""

import logging
import os
import time

import uvicorn

from app.db.database import engine

logger = logging.getLogger(__name__)


def main():
    if engine is None:
        raise RuntimeError("Set MYSQL_URL or DATABASE_URL for the cloud database.")
    for attempt in range(30):
        try:
            with engine.connect():
                break
        except Exception:
            if attempt == 29:
                raise RuntimeError("Could not connect to the cloud database.") from None
            logger.warning("Waiting for the cloud database.")
            time.sleep(3)
    uvicorn.run("app.cloud_main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), proxy_headers=True)


if __name__ == "__main__":
    main()

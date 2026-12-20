import logging
import time

import redis

from worker.config import WorkerSettings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("legal-worker")


def main() -> None:
    settings = WorkerSettings()
    client = redis.from_url(settings.redis_url)
    client.ping()
    logger.info("legal-worker connected to Redis and ready (job queue added in Phase 2)")

    while True:
        time.sleep(settings.poll_interval_seconds)


if __name__ == "__main__":
    main()

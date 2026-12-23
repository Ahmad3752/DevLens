import logging
from functools import lru_cache
from typing import Any


logger = logging.getLogger("devlens.redis")


def get_redis_client(settings: Any) -> Any | None:
    """Return the shared cache client, or None when caching is not configured."""
    redis_url = getattr(settings, "devlens_redis_url", None) or getattr(settings, "redis_url", None)
    if not redis_url:
        return None
    try:
        return _client_for_url(redis_url)
    except Exception as exc:
        # The URL holds the password, so the exception text stays out of the log.
        logger.warning("Redis client setup failed; caching disabled. error=%s", type(exc).__name__)
        return None


@lru_cache(maxsize=1)
def _client_for_url(redis_url: str) -> Any:
    import redis

    return redis.from_url(redis_url, decode_responses=True, socket_timeout=5, socket_connect_timeout=5)

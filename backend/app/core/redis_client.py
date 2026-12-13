"""Redis cache client with graceful fallback when Redis is unavailable."""

import json
import logging
from typing import Any, Optional

from backend.app.core.config import get_settings

logger = logging.getLogger(__name__)

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None  # type: ignore


class CacheClient:
    """Lightweight Redis wrapper that degrades safely if cache is offline."""

    def __init__(self, url: str) -> None:
        self._client = None
        if redis is not None:
            try:
                self._client = redis.Redis.from_url(
                    url,
                    decode_responses=True,
                    socket_connect_timeout=1,
                    socket_timeout=1,
                )
            except Exception as exc:  # pragma: no cover
                logger.warning("Redis initialization skipped: %s", exc)

    def ping(self) -> bool:
        """Check whether Redis is reachable."""
        if self._client is None:
            return False
        try:
            return bool(self._client.ping())
        except Exception:
            return False

    def get_json(self, key: str) -> Optional[Any]:
        """Retrieve and deserialize a JSON payload from Redis."""
        if self._client is None:
            return None
        try:
            raw = self._client.get(key)
            return json.loads(raw) if raw else None
        except Exception:
            return None

    def set_json(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        """Serialize and store a JSON payload in Redis with TTL."""
        if self._client is None:
            return False
        try:
            self._client.setex(key, ttl_seconds, json.dumps(value))
            return True
        except Exception:
            return False


def get_cache_client() -> CacheClient:
    """Return a configured CacheClient instance."""
    return CacheClient(get_settings().REDIS_URL)

"""Thread-safe in-memory TTL cache for external scientific archive responses."""

import threading
import time
from typing import Any, Optional


class TTLCache:
    """Simple bounded TTL cache with per-entry timestamps."""

    def __init__(self, default_ttl_seconds: int = 900, max_items: int = 256) -> None:
        self._ttl = default_ttl_seconds
        self._max_items = max_items
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            item = self._store.get(key)
            if item is None:
                return None
            expires_at, value = item
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self._ttl
        with self._lock:
            if len(self._store) >= self._max_items:
                # Evict oldest entry
                oldest_key = min(self._store, key=lambda k: self._store[k][0])
                del self._store[oldest_key]
            self._store[key] = (time.monotonic() + ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


archive_cache = TTLCache(default_ttl_seconds=900, max_items=256)

"""Shared resilient async HTTP helper with bounded retries for scientific archives."""

import asyncio
import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)


async def get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    retries: int = 1,
) -> httpx.Response:
    """Perform an HTTP GET with bounded retry on transient network or 5xx errors."""
    last_exc: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params, headers=headers)
            if resp.status_code >= 500 and attempt < retries:
                await asyncio.sleep(0.35)
                continue
            return resp
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            if attempt < retries:
                logger.debug("Transient HTTP error for %s (%s); retrying", url, type(exc).__name__)
                await asyncio.sleep(0.35)
                continue
            raise
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Unexpected retry termination")

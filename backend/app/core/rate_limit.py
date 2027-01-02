"""Lightweight, thread-safe in-memory sliding-window rate limiter.

Designed for single-instance FastAPI deployments (Render free/standard tier).
Honors `RATE_LIMIT_ENABLED=false` (e.g. during unit tests that run many requests).
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

_lock = threading.Lock()
_buckets: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def check_rate_limit(scope: str, key: str, max_requests: int, window_seconds: int = 60) -> None:
    if not get_settings().RATE_LIMIT_ENABLED:
        return
    now = time.monotonic()
    cutoff = now - window_seconds
    bucket_key = (scope, key)
    with _lock:
        dq = _buckets[bucket_key]
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - dq[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many requests. Please wait {retry_after} seconds and try again.",
                headers={"Retry-After": str(retry_after)},
            )
        dq.append(now)


def reset_rate_limits() -> None:
    """Clear all rate limit counters (used by tests)."""
    with _lock:
        _buckets.clear()

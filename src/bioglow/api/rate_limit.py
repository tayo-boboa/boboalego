"""Small in-process rate limiter shared by kid-facing endpoints."""

from __future__ import annotations

from collections import defaultdict
from time import monotonic

from bioglow.api.auth import Principal
from bioglow.api.errors import ApiError

RATE_LIMIT = 30
ANON_RATE_LIMIT = 10
RATE_WINDOW_SECONDS = 60.0
_HITS: dict[str, list[float]] = defaultdict(list)
_ANON_HITS: dict[str, list[float]] = defaultdict(list)


def check_rate(principal: Principal) -> None:
    """Raise a friendly 429 when one session asks too many questions."""
    now = monotonic()
    hits = [
        stamp
        for stamp in _HITS[principal.session_id]
        if now - stamp < RATE_WINDOW_SECONDS
    ]
    if len(hits) >= RATE_LIMIT:
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Too many questions at once. Take a breath and try again in a minute.",
        )
    hits.append(now)
    _HITS[principal.session_id] = hits


def check_anon_rate(key: str) -> None:
    """Throttle unauthenticated entry (visitor mode) by client key."""
    now = monotonic()
    hits = [
        stamp
        for stamp in _ANON_HITS[key]
        if now - stamp < RATE_WINDOW_SECONDS
    ]
    if len(hits) >= ANON_RATE_LIMIT:
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Too many visits at once. Wait a minute and try again.",
        )
    hits.append(now)
    _ANON_HITS[key] = hits

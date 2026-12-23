import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class RateLimiter:
    """Counts requests in memory. Enough here, because the app runs as one process."""

    def __init__(self) -> None:
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def allow(self, name: str, who: str, limit: int, seconds: int) -> bool:
        at = time.monotonic()
        if len(self._hits) > 10_000:
            self._hits.clear()
        hits = self._hits[name, who]
        while hits and hits[0] <= at - seconds:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(at)
        return True


def caller_address(request: Request) -> str:
    host = request.client.host if request.client else "unknown"
    # Behind our own Cloudflare tunnel every request comes from this computer, so the
    # tunnel's header names the real caller. From anywhere else the header could be faked.
    if host in {"127.0.0.1", "::1"}:
        return request.headers.get("cf-connecting-ip", host)
    return host


def limit(name: str, times: int, seconds: int = 60):
    async def check(request: Request) -> None:
        limiter: RateLimiter = request.app.state.limiter
        if not limiter.allow(name, caller_address(request), times, seconds):
            raise HTTPException(429, "Too many tries. Please wait a minute.")

    return check

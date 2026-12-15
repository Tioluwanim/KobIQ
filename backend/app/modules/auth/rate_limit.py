"""Fixed-window limits in Redis.

Per-IP limits are deliberately generous: campus Wi-Fi and mobile carriers put many
students behind one address. The per-account limits are the tight ones.
If Redis is unavailable these endpoints refuse requests rather than run unprotected.
"""

import hashlib
import logging
from dataclasses import dataclass

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.exceptions import RateLimitedError, ServiceUnavailableError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Limit:
    name: str
    max_requests: int
    window_seconds: int


LOGIN_PER_IP = Limit("login-ip", 100, 300)
LOGIN_PER_ACCOUNT = Limit("login-account", 10, 900)
REGISTER_PER_IP = Limit("register-ip", 50, 3600)
EMAIL_PER_IP = Limit("email-ip", 50, 3600)
EMAIL_PER_ACCOUNT = Limit("email-account", 3, 900)  # per address and IP
EMAIL_PER_ADDRESS = Limit("email-address", 20, 3600)  # caps mail bombing from many IPs
LOGIN_PER_ACCOUNT_TOTAL = Limit("login-account-total", 100, 3600)
VERIFY_PER_LINK = Limit("verify-link", 10, 900)
TOKEN_PER_IP = Limit("token-ip", 100, 300)
REFRESH_PER_IP = Limit("refresh-ip", 600, 300)
PASSWORD_CHANGE = Limit("password-change", 5, 900)


async def enforce(redis: Redis, limit: Limit, subject: str) -> None:
    digest = hashlib.sha256(subject.encode()).hexdigest()[:32]  # no emails in Redis keys
    key = f"ratelimit:{limit.name}:{digest}"
    try:
        async with redis.pipeline(transaction=True) as pipe:
            pipe.set(key, 0, ex=limit.window_seconds, nx=True)
            pipe.incr(key)
            pipe.ttl(key)
            _, count, ttl = await pipe.execute()
    except RedisError as exc:
        logger.error("rate limiter unavailable", extra={"error_type": type(exc).__name__})
        raise ServiceUnavailableError("Temporarily unavailable. Try again shortly.") from exc
    if count > limit.max_requests:
        raise RateLimitedError(retry_after=max(ttl, 1))

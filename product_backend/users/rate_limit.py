import hashlib
import hmac

from django.conf import settings
from redis import Redis
from redis.exceptions import RedisError


class RateLimitUnavailableError(Exception):
    pass


def check_limit(scope: str, identifier: str, limit: int, seconds: int = 600) -> int:
    secret = settings.SECRET_KEY
    url = settings.AUTH_RATE_LIMIT_REDIS_URL
    if not secret or not url:
        raise RateLimitUnavailableError
    digest = hmac.new(secret.encode(), identifier.encode(), hashlib.sha256).hexdigest()
    key = f'auth-rate:{scope}:{digest}'
    client = Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2)
    try:
        result = client.eval(
            "local n = redis.call('INCR', KEYS[1]); "
            "if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end; "
            "return {n, redis.call('TTL', KEYS[1])}",
            1,
            key,
            seconds,
        )
        count, ttl = result
        return max(int(ttl), 1) if int(count) > limit else 0
    except RedisError as exc:
        raise RateLimitUnavailableError from exc
    finally:
        client.close()

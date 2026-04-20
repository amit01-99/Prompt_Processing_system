import math
import time

import redis

from app.config import settings


class GlobalRateLimiter:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.limit = settings.provider_rate_limit_per_minute

    def acquire_or_delay(self) -> tuple[bool, int]:
        """
        Fixed-window counter.
        Returns (allowed, delay_seconds).
        """
        now = int(time.time())
        window = now // 60
        key = f"provider_rate_limit:{window}"

        current = self.redis.incr(key)
        if current == 1:
            self.redis.expire(key, 61)

        if current <= self.limit:
            return True, 0

        retry_after = 60 - (now % 60)
        return False, max(1, math.ceil(retry_after))

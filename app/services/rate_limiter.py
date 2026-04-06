"""
Redis Sliding Window Rate Limiter.

ALGORITHM (using Redis Sorted Sets):
Each tenant gets a sorted set: ratelimit:{tenant_id}
Each request adds its timestamp as both the score and member.

On each request:
1. Remove all entries older than the window (ZREMRANGEBYSCORE)
2. Count remaining entries (ZCARD)
3. If count >= limit → REJECT (return retry_after)
4. If count < limit → ADD this request's timestamp (ZADD)
5. Set TTL on the key to auto-cleanup (EXPIRE)

All 5 steps run in a single Lua script for ATOMICITY.

WHY SORTED SETS instead of INCR?
- INCR with EXPIRE = fixed window. Problem: if the window resets at second 60,
  a client can send 100 requests at second 59 and 100 more at second 61 =
  200 requests in 2 seconds.
- Sorted sets track individual timestamps, so the window truly "slides."

WHY LUA SCRIPT?
- Without Lua, two concurrent requests could both read count=99, both pass,
  and both add — exceeding the limit of 100.
- Lua scripts execute atomically in Redis (single-threaded).
"""

import time
from dataclasses import dataclass

import redis.asyncio as aioredis

from app.config import settings

# Lua script for atomic rate limiting
# KEYS[1] = ratelimit:{tenant_id}
# ARGV[1] = current time in milliseconds
# ARGV[2] = window start time (now - window_ms)
# ARGV[3] = rate limit (max requests in window)
# ARGV[4] = window TTL in seconds
# Returns: [allowed (0/1), current_count, retry_after_ms]
RATE_LIMIT_SCRIPT = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_start = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local window_ttl = tonumber(ARGV[4])

-- Step 1: Remove expired entries (older than window start)
redis.call('ZREMRANGEBYSCORE', key, 0, window_start)

-- Step 2: Count remaining entries
local current_count = redis.call('ZCARD', key)

-- Step 3: Check if over limit
if current_count >= limit then
    -- Calculate retry_after: time until oldest entry expires
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_after_ms = 0
    if #oldest > 0 then
        retry_after_ms = tonumber(oldest[2]) + (window_ttl * 1000) - now_ms
    end
    return {0, current_count, retry_after_ms}
end

-- Step 4: Add this request (use now_ms as both score and member)
-- Append a random suffix to make the member unique
redis.call('ZADD', key, now_ms, now_ms .. ':' .. math.random(1000000))

-- Step 5: Set TTL to auto-cleanup if no requests come
redis.call('EXPIRE', key, window_ttl + 1)

return {1, current_count + 1, 0}
"""


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""

    allowed: bool
    current_count: int
    limit: int
    retry_after: int  # seconds until the client can retry (0 if allowed)


class RedisRateLimiter:
    """Sliding window rate limiter backed by Redis sorted sets."""

    def __init__(self, redis_client: aioredis.Redis):
        self.redis = redis_client
        self._script_sha: str | None = None

    async def _ensure_script(self) -> str:
        """Load the Lua script into Redis (cached via SHA)."""
        if self._script_sha is None:
            self._script_sha = await self.redis.script_load(RATE_LIMIT_SCRIPT)
        return self._script_sha

    async def check_rate_limit(self, tenant_id: str, tier: str) -> RateLimitResult:
        """
        Check if a tenant has exceeded their rate limit.

        Args:
            tenant_id: UUID of the tenant
            tier: "free" or "pro" — determines the limit

        Returns:
            RateLimitResult with allowed=True/False and metadata
        """
        # Determine limit based on tier
        if tier == "pro":
            limit = settings.DEFAULT_RATE_LIMIT_PRO
        else:
            limit = settings.DEFAULT_RATE_LIMIT_FREE

        window_seconds = settings.RATE_LIMIT_WINDOW_SECONDS

        # Current time in milliseconds
        now_ms = int(time.time() * 1000)
        window_start_ms = now_ms - (window_seconds * 1000)

        key = f"ratelimit:{tenant_id}"

        # Execute the atomic Lua script
        script_sha = await self._ensure_script()
        try:
            result = await self.redis.evalsha(
                script_sha,
                1,  # number of KEYS
                key,  # KEYS[1]
                str(now_ms),  # ARGV[1]
                str(window_start_ms),  # ARGV[2]
                str(limit),  # ARGV[3]
                str(window_seconds),  # ARGV[4]
            )
        except aioredis.exceptions.NoScriptError:
            # Script was evicted from Redis cache — reload it
            self._script_sha = None
            script_sha = await self._ensure_script()
            result = await self.redis.evalsha(
                script_sha,
                1,
                key,
                str(now_ms),
                str(window_start_ms),
                str(limit),
                str(window_seconds),
            )

        allowed = bool(result[0])
        current_count = int(result[1])
        retry_after_ms = max(0, int(result[2]))
        retry_after_seconds = (retry_after_ms // 1000) + (1 if retry_after_ms % 1000 > 0 else 0)

        return RateLimitResult(
            allowed=allowed,
            current_count=current_count,
            limit=limit,
            retry_after=retry_after_seconds,
        )

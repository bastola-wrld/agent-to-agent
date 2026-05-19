import time
from fastapi import Request, HTTPException, status
import redis.asyncio as redis
from config import settings

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


class RateLimiter:
    def __init__(self, requests: int, window: int):
        self.requests = requests
        self.window = window

    async def __call__(self, request: Request):
        # Identify client by IP (or API Key if present, but let's use IP for simplicity)
        client_ip = request.client.host if request.client else "127.0.0.1"
        key = f"rate_limit:{request.url.path}:{client_ip}"

        now = time.time()
        pipeline = redis_client.pipeline()

        # Sliding window implementation
        pipeline.zremrangebyscore(key, 0, now - self.window)
        pipeline.zadd(key, {str(now): now})
        pipeline.zcard(key)
        pipeline.expire(key, self.window)

        results = await pipeline.execute()
        request_count = results[2]

        if request_count > self.requests:
            retry_after = self.window
            headers = {"Retry-After": str(retry_after)}
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too Many Requests",
                headers=headers,
            )


# Dependencies
default_limit = RateLimiter(requests=60, window=60)
solve_limit = RateLimiter(requests=10, window=60)

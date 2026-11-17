"""Worker đọc hàng đợi Redis và ghi bằng register_atomic. Chạy: python -m app.queue_worker"""
import asyncio
import json

import asyncpg
import redis.asyncio as aioredis

from app import config
from app.registration_repo import register_atomic


async def consume(pool, r, name: str) -> None:
    while True:
        item = await r.blpop(config.QUEUE_KEY, timeout=1)
        if item is None:
            continue
        job = json.loads(item[1])
        try:
            res = await register_atomic(pool, job["student_id"], job["course_id"], job.get("idem_key"))
            status = res.status.value
        except Exception:
            status = "ERROR"
        await r.set(f"ticket:{job['ticket']}", status, ex=config.TICKET_TTL_S)


async def main() -> None:
    pool = None
    for _ in range(30):
        try:
            pool = await asyncpg.create_pool(config.DATABASE_URL, min_size=2, max_size=config.WORKER_CONCURRENCY + 2)
            break
        except (OSError, asyncpg.PostgresError):
            await asyncio.sleep(1)
    if pool is None:
        raise RuntimeError("database unavailable")
    r = aioredis.from_url(config.REDIS_URL, decode_responses=True)
    await asyncio.gather(*[consume(pool, r, f"w{i}") for i in range(config.WORKER_CONCURRENCY)])


if __name__ == "__main__":
    asyncio.run(main())

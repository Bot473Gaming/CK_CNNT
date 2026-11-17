"""Worker đọc hàng đợi Redis và ghi bằng register_atomic. Chạy: python -m app.queue_worker

Độ bền: job được chuyển (BLMOVE) sang danh sách `reg:processing` và chỉ bị xoá (LREM) sau khi ticket đã có kết quả.
Khởi động lại worker sẽ đưa job còn dở trở lại hàng đợi (giả định chỉ có 1 container worker).
Chạy lại một job đã commit là an toàn (register_atomic idempotent), nhưng ticket khi đó có thể là DUPLICATE thay vì CREATED.
"""
import asyncio
import json

import asyncpg
import redis.asyncio as aioredis

from app import config
from app.registration_repo import register_atomic

TRANSIENT = (
    OSError,
    asyncio.TimeoutError,
    asyncpg.PostgresConnectionError,
    asyncpg.InterfaceError,
    asyncpg.TooManyConnectionsError,
    asyncpg.OperatorInterventionError,
)


async def handle_job(pool, r, raw: str) -> None:
    """Xử lý một job; luôn kết thúc bằng ack (LREM) hoặc đưa lại hàng đợi khi lỗi tạm thời."""
    try:
        job = json.loads(raw)
        ticket, student_id, course_id = job["ticket"], int(job["student_id"]), int(job["course_id"])
    except (ValueError, KeyError, TypeError):
        await r.lrem(config.QUEUE_PROCESSING_KEY, 1, raw)  # job hỏng: bỏ
        return
    try:
        status = (await register_atomic(pool, student_id, course_id, job.get("idem_key"))).status.value
    except TRANSIENT:
        await r.rpush(config.QUEUE_KEY, raw)  # lỗi tạm thời: xếp lại, không đóng ticket
        await r.lrem(config.QUEUE_PROCESSING_KEY, 1, raw)
        await asyncio.sleep(config.RETRY_BACKOFF_S)
        return
    except Exception:
        status = "ERROR"
    await r.set(f"ticket:{ticket}", status, ex=config.TICKET_TTL_S)
    await r.lrem(config.QUEUE_PROCESSING_KEY, 1, raw)


async def consume(pool, r) -> None:
    while True:
        try:
            raw = await r.blmove(config.QUEUE_KEY, config.QUEUE_PROCESSING_KEY, 1, "LEFT", "RIGHT")
            if raw is not None:
                await handle_job(pool, r, raw)
        except asyncio.CancelledError:
            raise
        except Exception:  # Redis/DB lỗi: không để consumer chết
            await asyncio.sleep(config.RETRY_BACKOFF_S)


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
    while await r.lmove(config.QUEUE_PROCESSING_KEY, config.QUEUE_KEY, "LEFT", "LEFT"):
        pass  # đưa job dở dang của lần chạy trước trở lại hàng đợi
    await asyncio.gather(*[consume(pool, r) for _ in range(config.WORKER_CONCURRENCY)])


if __name__ == "__main__":
    asyncio.run(main())

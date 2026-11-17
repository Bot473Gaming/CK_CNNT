import asyncio
import hmac
import json
import uuid
from contextlib import asynccontextmanager
from typing import Literal

import asyncpg
import redis.asyncio as aioredis
from fastapi import FastAPI, Header, HTTPException, Path, Query, Request
from fastapi.responses import JSONResponse
from prometheus_client import Gauge
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field

from app import config
from app.registration_repo import (
    RegisterStatus,
    get_course,
    register_atomic,
    register_naive,
    reset_course,
)

HTTP_BY_STATUS = {
    RegisterStatus.CREATED: 201,
    RegisterStatus.DUPLICATE: 200,
    RegisterStatus.FULL: 409,
    RegisterStatus.NOT_FOUND: 404,
    RegisterStatus.KEY_REUSED: 422,
}

DB_ERRORS = (
    OSError,
    asyncio.TimeoutError,
    asyncpg.PostgresConnectionError,
    asyncpg.InterfaceError,
    asyncpg.TooManyConnectionsError,
    asyncpg.OperatorInterventionError,
)

INT32_MAX = 2_147_483_647

DB_POOL_IN_USE = Gauge("db_pool_in_use", "Số kết nối DB đang dùng")


class RegisterBody(BaseModel):
    student_id: int = Field(gt=0, le=INT32_MAX)
    course_id: int = Field(gt=0, le=INT32_MAX)


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        pool = None
        for _ in range(30):
            try:
                pool = await asyncpg.create_pool(
                    config.DATABASE_URL,
                    min_size=config.POOL_MIN,
                    max_size=config.POOL_MAX,
                    command_timeout=5,
                )
                break
            except (OSError, asyncpg.PostgresError):
                await asyncio.sleep(1)
        if pool is None:
            raise RuntimeError("database unavailable")
        app.state.pool = pool
        app.state.redis = aioredis.from_url(config.REDIS_URL, decode_responses=True) if config.REDIS_URL else None
        DB_POOL_IN_USE.set_function(lambda: pool.get_size() - pool.get_idle_size())
        yield
        if app.state.redis:
            await app.state.redis.aclose()
        await pool.close()

    app = FastAPI(title="Dang ky hoc phan", lifespan=lifespan)
    Instrumentator().instrument(app).expose(app, include_in_schema=False)

    @app.exception_handler(asyncio.TimeoutError)
    async def _timeout(_: Request, __):
        return JSONResponse({"status": "UNAVAILABLE"}, status_code=503)

    async def guarded(coro):
        try:
            return await asyncio.wait_for(coro, config.REQUEST_TIMEOUT_S)
        except DB_ERRORS:
            raise HTTPException(status_code=503, detail="database unavailable")

    @app.post("/register")
    async def register(
        body: RegisterBody,
        request: Request,
        mode: Literal["atomic", "naive", "queue"] = Query("atomic"),
        idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
    ):
        pool = request.app.state.pool
        if mode == "queue":
            r = request.app.state.redis
            if r is None:
                raise HTTPException(status_code=501, detail="queue disabled")
            ticket = uuid.uuid4().hex
            job = json.dumps({"ticket": ticket, "student_id": body.student_id,
                              "course_id": body.course_id, "idem_key": idempotency_key})
            try:
                if await asyncio.wait_for(r.llen(config.QUEUE_KEY), config.REQUEST_TIMEOUT_S) >= config.QUEUE_MAX_DEPTH:
                    return JSONResponse({"status": "QUEUE_FULL"}, status_code=503)
                async with r.pipeline(transaction=False) as pipe:
                    pipe.set(f"ticket:{ticket}", "PENDING", ex=config.TICKET_TTL_S)
                    pipe.rpush(config.QUEUE_KEY, job)
                    await asyncio.wait_for(pipe.execute(), config.REQUEST_TIMEOUT_S)
            except (OSError, asyncio.TimeoutError, aioredis.RedisError):
                raise HTTPException(status_code=503, detail="queue unavailable")
            return JSONResponse({"status": "QUEUED", "ticket": ticket}, status_code=202)
        if mode == "naive":
            if not config.ENABLE_NAIVE:
                raise HTTPException(status_code=403, detail="naive mode disabled")
            coro = register_naive(
                pool, body.student_id, body.course_id, idempotency_key, config.NAIVE_DELAY_MS
            )
        else:
            coro = register_atomic(pool, body.student_id, body.course_id, idempotency_key)
        result = await guarded(coro)
        payload = {"status": result.status.value}
        if result.seats_left is not None:
            payload["seats_left"] = result.seats_left
        return JSONResponse(payload, status_code=HTTP_BY_STATUS[result.status])

    @app.get("/courses/{course_id}")
    async def course(request: Request, course_id: int = Path(gt=0, le=INT32_MAX)):
        c = await guarded(get_course(request.app.state.pool, course_id))
        if c is None:
            raise HTTPException(status_code=404, detail="course not found")
        return c

    @app.post("/admin/reset")
    async def admin_reset(
        request: Request,
        course_id: int = Query(gt=0, le=INT32_MAX),
        capacity: int = Query(gt=-1, le=INT32_MAX),
        x_admin_token: str = Header(""),
    ):
        if not config.ENABLE_ADMIN or not config.ADMIN_TOKEN:
            raise HTTPException(status_code=403, detail="admin disabled")
        if not hmac.compare_digest(x_admin_token, config.ADMIN_TOKEN):
            raise HTTPException(status_code=401, detail="invalid admin token")
        await guarded(reset_course(request.app.state.pool, course_id, capacity))
        return {"course_id": course_id, "capacity": capacity}

    @app.get("/tickets/{ticket}")
    async def ticket_status(ticket: str, request: Request):
        r = request.app.state.redis
        if r is None:
            raise HTTPException(status_code=501, detail="queue disabled")
        try:
            status = await asyncio.wait_for(r.get(f"ticket:{ticket}"), config.REQUEST_TIMEOUT_S)
        except (OSError, asyncio.TimeoutError, aioredis.RedisError):
            raise HTTPException(status_code=503, detail="queue unavailable")
        if status is None:
            raise HTTPException(status_code=404, detail="ticket not found")
        return {"ticket": ticket, "status": status}

    @app.get("/health")
    async def health(request: Request):
        try:
            await asyncio.wait_for(request.app.state.pool.fetchval("SELECT 1"), 2)
        except Exception:
            return JSONResponse({"status": "DOWN", "instance": config.INSTANCE}, status_code=503)
        return {"status": "UP", "instance": config.INSTANCE}

    return app

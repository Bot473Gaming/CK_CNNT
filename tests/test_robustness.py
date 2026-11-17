"""Kiểm thử mức đơn vị cho các nhánh lỗi (không cần Redis/nginx), dùng app thật + DB local."""
import asyncio
import json

import asyncpg
import httpx
import pytest

from app import config, main
from app.queue_worker import handle_job


@pytest.fixture
async def asgi_client():
    app = main.create_app()
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            yield app, c


@pytest.mark.parametrize("exc", [asyncpg.AdminShutdownError("terminating"), asyncpg.CannotConnectNowError("starting up")])
async def test_db_shutdown_or_startup_maps_to_503(asgi_client, monkeypatch, exc):
    _, c = asgi_client

    async def boom(*a, **k):
        raise exc
    monkeypatch.setattr(main, "register_atomic", boom)
    r = await c.post("/register", json={"student_id": 1, "course_id": 2})
    assert r.status_code == 503


@pytest.mark.parametrize("path,body", [("/register", {"student_id": 3_000_000_000, "course_id": 1}),
                                      ("/register", {"student_id": 1, "course_id": 3_000_000_000})])
async def test_ids_beyond_int32_rejected_422(asgi_client, path, body):
    _, c = asgi_client
    assert (await c.post(path, json=body)).status_code == 422


async def test_course_id_beyond_int32_rejected_422(asgi_client):
    _, c = asgi_client
    assert (await c.get("/courses/3000000000")).status_code == 422


class FakeRedis:
    def __init__(self, depth=0):
        self.depth = depth
        self.pushed, self.sets, self.acked = [], {}, []

    async def llen(self, key):
        return self.depth

    def pipeline(self, transaction=False):
        raise AssertionError("must not enqueue when queue is full")

    async def set(self, key, val, ex=None):
        self.sets[key] = val

    async def aclose(self):
        pass

    async def rpush(self, key, val):
        self.pushed.append(val)

    async def lrem(self, key, count, val):
        self.acked.append(val)


async def test_queue_full_returns_503_without_enqueue(asgi_client, monkeypatch):
    app, c = asgi_client
    app.state.redis = FakeRedis(depth=config.QUEUE_MAX_DEPTH)
    r = await c.post("/register", params={"mode": "queue"}, json={"student_id": 1, "course_id": 2})
    assert r.status_code == 503 and r.json()["status"] == "QUEUE_FULL"


JOB = json.dumps({"ticket": "t1", "student_id": 1, "course_id": 2, "idem_key": None})


async def test_worker_transient_db_error_requeues_not_error_ticket(monkeypatch):
    from app import queue_worker

    async def boom(*a, **k):
        raise OSError("db down")
    monkeypatch.setattr(queue_worker, "register_atomic", boom)
    r = FakeRedis()
    await handle_job(object(), r, JOB)
    assert "ticket:t1" not in r.sets and r.pushed == [JOB] and r.acked == [JOB]


async def test_worker_bad_job_is_dropped_and_acked():
    r = FakeRedis()
    await handle_job(object(), r, "{not json")
    assert r.acked == ["{not json"] and not r.pushed


async def test_worker_success_sets_ticket_then_acks(monkeypatch):
    from app import queue_worker
    from app.registration_repo import RegisterResult, RegisterStatus

    async def ok(*a, **k):
        return RegisterResult(RegisterStatus.CREATED, 0)
    monkeypatch.setattr(queue_worker, "register_atomic", ok)
    r = FakeRedis()
    await handle_job(object(), r, JOB)
    assert r.sets["ticket:t1"] == "CREATED" and r.acked == [JOB]

import os

import asyncpg
import pytest

from envload import load_env

load_env()

APP_DSN = os.getenv("DATABASE_URL", "postgresql://app_rw:app_rw_pw@localhost:5433/registration")
ADMIN_DSN = os.getenv("ADMIN_DATABASE_URL", "postgresql://postgres:postgres@localhost:5433/registration")
BACKUP_DSN = os.getenv("BACKUP_DATABASE_URL", "postgresql://backup_ro:backup_ro_pw@localhost:5433/registration")
API_URL = os.getenv("API_URL", "http://localhost:8080")


@pytest.fixture
async def admin_conn():
    conn = await asyncpg.connect(ADMIN_DSN)
    yield conn
    await conn.close()


@pytest.fixture
async def pool():
    p = await asyncpg.create_pool(APP_DSN, min_size=5, max_size=30)
    yield p
    await p.close()
ADMIN_HEADERS = {"X-Admin-Token": os.getenv("ADMIN_TOKEN", "")}


@pytest.fixture
async def api():
    import httpx
    async with httpx.AsyncClient(base_url=API_URL, timeout=30,
                                 limits=httpx.Limits(max_connections=600)) as c:
        yield c


@pytest.fixture
def fresh_course(api):
    async def _make(capacity: int, course_id: int = 2) -> int:
        r = await api.post("/admin/reset", params={"course_id": course_id, "capacity": capacity},
                           headers=ADMIN_HEADERS)
        assert r.status_code == 200
        return course_id
    return _make

import os

import asyncpg
import pytest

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
ADMIN_HEADERS = {"X-Admin-Token": os.getenv("ADMIN_TOKEN", "lab-admin-token")}

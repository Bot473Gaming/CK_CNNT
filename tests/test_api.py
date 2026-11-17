import subprocess
import time
import uuid

import httpx
import pytest

from conftest import ADMIN_HEADERS, API_URL

COURSE = 2


@pytest.fixture
async def client():
    async with httpx.AsyncClient(base_url=API_URL, timeout=10) as c:
        r = await c.post("/admin/reset", params={"course_id": COURSE, "capacity": 1}, headers=ADMIN_HEADERS)
        assert r.status_code == 200
        yield c


async def test_register_created_201(client):
    r = await client.post("/register", json={"student_id": 1, "course_id": COURSE})
    assert r.status_code == 201
    assert r.json() == {"status": "CREATED", "seats_left": 0}


async def test_register_twice_returns_200_duplicate(client):
    await client.post("/register", json={"student_id": 1, "course_id": COURSE})
    r = await client.post("/register", json={"student_id": 1, "course_id": COURSE})
    assert r.status_code == 200 and r.json()["status"] == "DUPLICATE"


async def test_unknown_course_404(client):
    r = await client.post("/register", json={"student_id": 1, "course_id": 999})
    assert r.status_code == 404 and r.json()["status"] == "NOT_FOUND"


async def test_unknown_student_404(client):
    r = await client.post("/register", json={"student_id": 99999, "course_id": COURSE})
    assert r.status_code == 404


async def test_full_returns_409(client):
    await client.post("/register", json={"student_id": 1, "course_id": COURSE})
    r = await client.post("/register", json={"student_id": 2, "course_id": COURSE})
    assert r.status_code == 409 and r.json()["status"] == "FULL"


async def test_invalid_body_422(client):
    r = await client.post("/register", json={"student_id": "abc"})
    assert r.status_code == 422


async def test_key_reused_422(client):
    await client.post("/admin/reset", params={"course_id": COURSE, "capacity": 5}, headers=ADMIN_HEADERS)
    k = str(uuid.uuid4())
    h = {"Idempotency-Key": k}
    assert (await client.post("/register", json={"student_id": 1, "course_id": COURSE}, headers=h)).status_code == 201
    r = await client.post("/register", json={"student_id": 2, "course_id": COURSE}, headers=h)
    assert r.status_code == 422 and r.json()["status"] == "KEY_REUSED"


async def test_get_course(client):
    r = await client.get(f"/courses/{COURSE}")
    assert r.status_code == 200 and r.json()["capacity"] == 1
    assert (await client.get("/courses/999")).status_code == 404


async def test_health_200(client):
    assert (await client.get("/health")).status_code == 200


async def test_health_503_when_db_down(client):
    subprocess.run(["docker", "compose", "stop", "postgres"], check=True, capture_output=True)
    try:
        r = await client.get("/health")
        assert r.status_code == 503
        r = await client.post("/register", json={"student_id": 1, "course_id": COURSE})
        assert r.status_code == 503
    finally:
        subprocess.run(["docker", "compose", "start", "postgres"], check=True, capture_output=True)
        for _ in range(30):
            time.sleep(1)
            try:
                if (await client.get("/health")).status_code == 200:
                    break
            except httpx.HTTPError:
                pass


async def test_admin_reset_requires_token(client):
    r = await client.post("/admin/reset", params={"course_id": COURSE, "capacity": 1})
    assert r.status_code == 401
    r = await client.post(
        "/admin/reset", params={"course_id": COURSE, "capacity": 1}, headers={"X-Admin-Token": "wrong"}
    )
    assert r.status_code == 401

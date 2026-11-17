import asyncio

import pytest

from app.registration_repo import (
    RegisterStatus,
    get_course,
    register_atomic,
    register_naive,
    reset_course,
)

COURSE = 2


@pytest.fixture(autouse=True)
async def _reset(pool):
    await reset_course(pool, COURSE, 1)
    yield
    await reset_course(pool, COURSE, 1)


async def test_atomic_valid_decrements_one(pool):
    await reset_course(pool, COURSE, 5)
    r = await register_atomic(pool, 1, COURSE, None)
    assert r.status == RegisterStatus.CREATED and r.seats_left == 4
    c = await get_course(pool, COURSE)
    assert c["seats_left"] == 4 and c["registered"] == 1


async def test_atomic_last_seat_race_never_oversells(pool):
    results = await asyncio.gather(*[register_atomic(pool, s, COURSE, None) for s in range(1, 201)])
    statuses = [r.status for r in results]
    assert statuses.count(RegisterStatus.CREATED) == 1
    assert statuses.count(RegisterStatus.FULL) == 199
    c = await get_course(pool, COURSE)
    assert c["registered"] == 1 and c["seats_left"] == 0


async def test_atomic_same_student_50_parallel_single_row(pool):
    await reset_course(pool, COURSE, 10)
    results = await asyncio.gather(*[register_atomic(pool, 7, COURSE, None) for _ in range(50)])
    statuses = [r.status for r in results]
    assert statuses.count(RegisterStatus.CREATED) == 1
    assert statuses.count(RegisterStatus.DUPLICATE) == 49
    c = await get_course(pool, COURSE)
    assert c["registered"] == 1 and c["seats_left"] == 9


async def test_full_rollback_leaves_no_orphan(pool):
    await register_atomic(pool, 1, COURSE, None)
    r = await register_atomic(pool, 2, COURSE, None)
    assert r.status == RegisterStatus.FULL
    c = await get_course(pool, COURSE)
    assert c["registered"] == 1


async def test_key_reused_different_student(pool):
    await reset_course(pool, COURSE, 5)
    await register_atomic(pool, 1, COURSE, "key-1")
    r = await register_atomic(pool, 2, COURSE, "key-1")
    assert r.status == RegisterStatus.KEY_REUSED
    c = await get_course(pool, COURSE)
    assert c["seats_left"] == 4 and c["registered"] == 1


async def test_unknown_course_and_student_not_found(pool):
    assert (await register_atomic(pool, 1, 999, None)).status == RegisterStatus.NOT_FOUND
    assert (await register_atomic(pool, 99999, COURSE, None)).status == RegisterStatus.NOT_FOUND


@pytest.mark.race
async def test_naive_oversells(pool):
    results = await asyncio.gather(*[register_naive(pool, s, COURSE, None) for s in range(1, 201)])
    created = [r for r in results if r.status == RegisterStatus.CREATED]
    c = await get_course(pool, COURSE)
    assert len(created) > 1
    assert c["registered"] > 1  # vượt capacity = 1: race check-then-act

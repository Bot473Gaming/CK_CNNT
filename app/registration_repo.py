"""Hai cơ chế ghi đăng ký: atomic (đúng) và naive (check-then-act, có race để đối chứng)."""
import asyncio
from dataclasses import dataclass
from enum import Enum

import asyncpg


class RegisterStatus(str, Enum):
    CREATED = "CREATED"
    DUPLICATE = "DUPLICATE"
    FULL = "FULL"
    NOT_FOUND = "NOT_FOUND"
    KEY_REUSED = "KEY_REUSED"


@dataclass(frozen=True)
class RegisterResult:
    status: RegisterStatus
    seats_left: int | None = None


class _Full(Exception):
    """Dùng để rollback transaction khi hết chỗ."""


INSERT_SQL = (
    "INSERT INTO registrations(student_id, course_id, idem_key) "
    "VALUES ($1, $2, $3) ON CONFLICT DO NOTHING RETURNING id"
)


async def _classify_conflict(conn, student_id: int, course_id: int) -> RegisterResult:
    """INSERT bị bỏ qua: trùng (student, course) -> DUPLICATE; ngược lại key đã dùng cho yêu cầu khác."""
    seats = await conn.fetchval("SELECT seats_left FROM courses WHERE id=$1", course_id)
    exists = await conn.fetchval(
        "SELECT 1 FROM registrations WHERE student_id=$1 AND course_id=$2", student_id, course_id
    )
    if exists:
        return RegisterResult(RegisterStatus.DUPLICATE, seats)
    return RegisterResult(RegisterStatus.KEY_REUSED, seats)


async def register_atomic(pool, student_id: int, course_id: int, idem_key: str | None) -> RegisterResult:
    """INSERT (UNIQUE chặn trùng) + UPDATE ... WHERE seats_left > 0 trong 1 transaction."""
    async with pool.acquire() as conn:
        try:
            async with conn.transaction():
                row = await conn.fetchrow(INSERT_SQL, student_id, course_id, idem_key)
                if row is None:
                    return await _classify_conflict(conn, student_id, course_id)
                seats = await conn.fetchval(
                    "UPDATE courses SET seats_left = seats_left - 1 "
                    "WHERE id=$1 AND seats_left > 0 RETURNING seats_left",
                    course_id,
                )
                if seats is None:
                    raise _Full
                return RegisterResult(RegisterStatus.CREATED, seats)
        except _Full:
            return RegisterResult(RegisterStatus.FULL, 0)
        except asyncpg.ForeignKeyViolationError:
            return RegisterResult(RegisterStatus.NOT_FOUND)


async def register_naive(
    pool, student_id: int, course_id: int, idem_key: str | None, delay_ms: int = 10
) -> RegisterResult:
    """Đối chứng: đọc seats_left, kiểm tra, ghi sau — hai request cùng đọc thấy còn chỗ."""
    async with pool.acquire() as conn:
        seen = await conn.fetchval("SELECT seats_left FROM courses WHERE id=$1", course_id)
    if seen is None:
        return RegisterResult(RegisterStatus.NOT_FOUND)
    if seen <= 0:
        return RegisterResult(RegisterStatus.FULL, 0)
    await asyncio.sleep(delay_ms / 1000)
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(INSERT_SQL, student_id, course_id, idem_key)
        except asyncpg.ForeignKeyViolationError:
            return RegisterResult(RegisterStatus.NOT_FOUND)
        if row is None:
            return await _classify_conflict(conn, student_id, course_id)
        await conn.execute("UPDATE courses SET seats_left=$2 WHERE id=$1", course_id, seen - 1)
    return RegisterResult(RegisterStatus.CREATED, seen - 1)


async def get_course(pool, course_id: int) -> dict | None:
    row = await pool.fetchrow(
        "SELECT c.id, c.code, c.capacity, c.seats_left, "
        "(SELECT count(*) FROM registrations r WHERE r.course_id = c.id) AS registered "
        "FROM courses c WHERE c.id=$1",
        course_id,
    )
    return dict(row) if row else None


async def reset_course(pool, course_id: int, capacity: int) -> None:
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("DELETE FROM registrations WHERE course_id=$1", course_id)
            await conn.execute(
                "UPDATE courses SET capacity=$2, seats_left=$2 WHERE id=$1", course_id, capacity
            )

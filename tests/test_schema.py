import asyncpg
import pytest

from conftest import BACKUP_DSN


async def test_duplicate_student_course_rejected(admin_conn):
    await admin_conn.execute("DELETE FROM registrations WHERE course_id=1 AND student_id=1")
    await admin_conn.execute("INSERT INTO registrations(student_id, course_id) VALUES (1,1)")
    with pytest.raises(asyncpg.UniqueViolationError):
        await admin_conn.execute("INSERT INTO registrations(student_id, course_id) VALUES (1,1)")
    await admin_conn.execute("DELETE FROM registrations WHERE course_id=1 AND student_id=1")


async def test_negative_seats_rejected(admin_conn):
    with pytest.raises(asyncpg.CheckViolationError):
        await admin_conn.execute("UPDATE courses SET seats_left=-1 WHERE id=1")


async def test_seed_counts(admin_conn):
    assert await admin_conn.fetchval("SELECT count(*) FROM students") == 3000
    assert await admin_conn.fetchval("SELECT count(*) FROM courses") == 2


async def test_backup_ro_cannot_insert():
    conn = await asyncpg.connect(BACKUP_DSN)
    try:
        with pytest.raises(asyncpg.InsufficientPrivilegeError):
            await conn.execute("INSERT INTO registrations(student_id, course_id) VALUES (2,1)")
    finally:
        await conn.close()

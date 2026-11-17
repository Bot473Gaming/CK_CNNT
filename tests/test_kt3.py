import asyncio
import uuid

import evidence


async def test_kt3_same_request_twice_single_row(api, fresh_course):
    cid = await fresh_course(5)
    h = {"Idempotency-Key": str(uuid.uuid4())}
    r1 = await api.post("/register", json={"student_id": 3, "course_id": cid}, headers=h)
    r2 = await api.post("/register", json={"student_id": 3, "course_id": cid}, headers=h)
    c = (await api.get(f"/courses/{cid}")).json()
    ok = (r1.status_code, r2.status_code) == (201, 200) and c["registered"] == 1 and c["seats_left"] == 4
    evidence.check("KT3-retry", "student=3 gửi lại cùng request + Idempotency-Key", "201 rồi 200; registered=1; seats_left=4",
                   f"{r1.status_code} rồi {r2.status_code}; registered={c['registered']}, seats_left={c['seats_left']}", ok)


async def test_kt3_same_student_parallel_single_row(api, fresh_course):
    cid = await fresh_course(10)
    rs = await asyncio.gather(*[api.post("/register", json={"student_id": 9, "course_id": cid}) for _ in range(50)])
    codes = [r.status_code for r in rs]
    c = (await api.get(f"/courses/{cid}")).json()
    ok = codes.count(201) == 1 and codes.count(200) == 49 and c["registered"] == 1 and c["seats_left"] == 9
    evidence.check("KT3-parallel", "student=9 gửi 50 request song song", "201x1, 200x49; registered=1; seats_left=9",
                   f"201x{codes.count(201)}, 200x{codes.count(200)}; registered={c['registered']}, seats_left={c['seats_left']}", ok)

import asyncio

import evidence

N = 500


async def _burst(api, cid, mode):
    reqs = [api.post("/register", params={"mode": mode}, json={"student_id": s, "course_id": cid})
            for s in range(1, N + 1)]
    return await asyncio.gather(*reqs)


async def test_kt2_concurrent_last_seat_atomic_no_oversell(api, fresh_course):
    cid = await fresh_course(1)
    rs = await _burst(api, cid, "atomic")
    codes = [r.status_code for r in rs]
    c = (await api.get(f"/courses/{cid}")).json()
    ok = codes.count(201) == 1 and c["registered"] == 1 and c["seats_left"] == 0
    evidence.check("KT2-atomic", f"capacity=1; {N} concurrent distinct students, mode=atomic",
                   "exactly one 201; registered=1; seats_left=0",
                   f"201x{codes.count(201)}, 409x{codes.count(409)}, 429x{codes.count(429)}; "
                   f"registered={c['registered']}, seats_left={c['seats_left']}", ok)


async def test_kt2_naive_mode_oversells(api, fresh_course):
    cid = await fresh_course(1)
    rs = await _burst(api, cid, "naive")
    codes = [r.status_code for r in rs]
    c = (await api.get(f"/courses/{cid}")).json()
    ok = c["registered"] > 1  # chứng minh race check-then-act
    evidence.check("KT2-naive", f"capacity=1; {N} concurrent distinct students, mode=naive",
                   "oversell: registered > capacity (đối chứng)",
                   f"201x{codes.count(201)}, 429x{codes.count(429)}; registered={c['registered']}", ok)

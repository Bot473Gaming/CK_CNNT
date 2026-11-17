import asyncio
import time

import evidence

N = 500


async def _drain(api, tickets, timeout=60):
    pending = set(tickets)
    results = {}
    deadline = time.time() + timeout
    while pending and time.time() < deadline:
        batch = list(pending)[:100]
        rs = await asyncio.gather(*[api.get(f"/tickets/{t}") for t in batch])
        for t, r in zip(batch, rs):
            body = r.json()
            if body["status"] != "PENDING":
                results[t] = body["status"]
                pending.discard(t)
        if pending:
            await asyncio.sleep(0.2)
    return results, pending


async def test_queue_last_seat_no_oversell(api, fresh_course):
    cid = await fresh_course(1)
    rs = await asyncio.gather(*[api.post("/register", params={"mode": "queue"},
                                         json={"student_id": s, "course_id": cid}) for s in range(1, N + 1)])
    tickets = [r.json()["ticket"] for r in rs if r.status_code == 202]
    assert tickets, "no request was queued"
    results, pending = await _drain(api, tickets)
    created = list(results.values()).count("CREATED")
    c = (await api.get(f"/courses/{cid}")).json()
    ok = not pending and created == 1 and c["registered"] == 1 and c["seats_left"] == 0
    evidence.check("QUEUE-last-seat", f"capacity=1; {N} concurrent mode=queue",
                   "mọi ticket xử lý xong; đúng 1 CREATED; registered=1",
                   f"queued={len(tickets)}, CREATED={created}, pending={len(pending)}, registered={c['registered']}", ok)


async def test_queue_duplicate_single_row(api, fresh_course):
    cid = await fresh_course(10)
    rs = await asyncio.gather(*[api.post("/register", params={"mode": "queue"},
                                         json={"student_id": 11, "course_id": cid}) for _ in range(50)])
    tickets = [r.json()["ticket"] for r in rs if r.status_code == 202]
    results, pending = await _drain(api, tickets)
    vals = list(results.values())
    c = (await api.get(f"/courses/{cid}")).json()
    ok = not pending and vals.count("CREATED") == 1 and vals.count("DUPLICATE") == len(tickets) - 1 and c["registered"] == 1
    evidence.check("QUEUE-duplicate", "student=11 gửi 50 request mode=queue",
                   "đúng 1 CREATED, còn lại DUPLICATE; registered=1",
                   f"CREATED={vals.count('CREATED')}, DUPLICATE={vals.count('DUPLICATE')}, registered={c['registered']}", ok)


async def test_ticket_unknown_404(api):
    r = await api.get("/tickets/does-not-exist")
    assert r.status_code == 404

import evidence


async def test_kt1_valid_registration_decrements_exactly_one(api, fresh_course):
    cid = await fresh_course(5)
    r = await api.post("/register", json={"student_id": 1, "course_id": cid})
    c = (await api.get(f"/courses/{cid}")).json()
    ok = r.status_code == 201 and c["seats_left"] == 4 and c["registered"] == 1
    evidence.check("KT1", "capacity=5; POST /register student=1", "201, seats_left=4, registered=1",
                   f"{r.status_code}, seats_left={c['seats_left']}, registered={c['registered']}", ok)

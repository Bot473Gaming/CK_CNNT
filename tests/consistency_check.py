"""Kiểm tra nhất quán sau tải: registered <= capacity và registered == capacity - seats_left."""
import argparse
import asyncio
import csv
import datetime as dt
import os
import sys
from pathlib import Path

import asyncpg

DSN = os.getenv("ADMIN_DATABASE_URL", "postgresql://postgres:postgres@localhost:5433/registration")
OUT = Path(__file__).resolve().parent.parent / "results" / "consistency.csv"


async def main(label: str, course_id: int) -> int:
    conn = await asyncpg.connect(DSN)
    try:
        row = await conn.fetchrow(
            "SELECT c.capacity, c.seats_left, (SELECT count(*) FROM registrations r WHERE r.course_id=c.id) AS registered, "
            "(SELECT count(*) - count(DISTINCT student_id) FROM registrations r WHERE r.course_id=c.id) AS dup_rows "
            "FROM courses c WHERE c.id=$1", course_id)
    finally:
        await conn.close()
    ok = (row["registered"] <= row["capacity"] and row["registered"] == row["capacity"] - row["seats_left"]
          and row["dup_rows"] == 0)
    new = not OUT.exists()
    with OUT.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp_iso", "label", "capacity", "seats_left", "registered", "dup_rows", "consistent"])
        w.writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), label, row["capacity"],
                    row["seats_left"], row["registered"], row["dup_rows"], "YES" if ok else "NO"])
    print(f"consistency {label}: capacity={row['capacity']} seats_left={row['seats_left']} "
          f"registered={row['registered']} dup_rows={row['dup_rows']} -> {'OK' if ok else 'VIOLATION'}")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="manual")
    ap.add_argument("--course-id", type=int, default=1)
    a = ap.parse_args()
    sys.exit(asyncio.run(main(a.label, a.course_id)))

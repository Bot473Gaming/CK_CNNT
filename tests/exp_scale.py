"""Thí nghiệm I6: tăng instance/CPU có sửa được race không? Ghi results/scale-vs-race.csv.
Cảnh báo: dừng/khởi động api2 và đổi giới hạn CPU của container đang chạy (khôi phục ở cuối)."""
import asyncio
import csv
import datetime as dt
import subprocess
import time
from collections import Counter
from pathlib import Path

import os

import httpx

from envload import load_env

load_env()
API = os.getenv("API_URL", "http://localhost:8080")
HDR = {"X-Admin-Token": os.environ["ADMIN_TOKEN"]}
OUT = Path(__file__).resolve().parent.parent / "results" / "scale-vs-race.csv"
N, TRIALS = 500, 3


def sh(*cmd):
    subprocess.run(cmd, check=True, capture_output=True)


async def healthy_instances(c):
    seen = set()
    for _ in range(30):
        try:
            seen.add((await c.get("/health")).json()["instance"])
        except Exception:
            pass
    return seen


async def trial(c, mode):
    await c.post("/admin/reset", params={"course_id": 2, "capacity": 1}, headers=HDR)
    rs = await asyncio.gather(*[c.post("/register", params={"mode": mode},
                                       json={"student_id": s, "course_id": 2}) for s in range(1, N + 1)])
    codes = Counter(r.status_code for r in rs)
    info = (await c.get("/courses/2")).json()
    return info["registered"], info["seats_left"], dict(codes)


async def main():
    rows = []
    async with httpx.AsyncClient(base_url=API, timeout=60, limits=httpx.Limits(max_connections=600)) as c:
        configs = [("1 instance, 1 CPU", lambda: sh("docker", "compose", "stop", "api2")),
                   ("2 instance, 1 CPU", lambda: (sh("docker", "compose", "start", "api2"), time.sleep(14))),
                   ("2 instance, 2 CPU", lambda: sh("docker", "update", "--cpus", "2", "dkhp-api1-1", "dkhp-api2-1"))]
        try:
            for label, setup in configs:
                setup()
                inst = await healthy_instances(c)
                for mode in ("naive", "atomic"):
                    for t in range(1, TRIALS + 1):
                        reg, seats, codes = await trial(c, mode)
                        rows.append([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), label,
                                     "+".join(sorted(inst)), mode, t, reg, seats, codes])
                        print(rows[-1])
        finally:
            sh("docker", "update", "--cpus", "1", "dkhp-api1-1", "dkhp-api2-1")
            subprocess.run(["docker", "compose", "start", "api2"], capture_output=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp_iso", "config", "instances_seen", "mode", "trial", "registered", "seats_left", "status_codes"])
        w.writerows(rows)


asyncio.run(main())

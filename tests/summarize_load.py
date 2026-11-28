"""Tổng hợp summary k6 + docker stats thành bảng markdown (docs/do-luong/do-hieu-nang-bang.md)."""
import csv
import sys
import glob
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "results"
TAG = sys.argv[1] if len(sys.argv) > 1 else "k6"
rows = []
for f in sorted(glob.glob(str(R / f"{TAG}-*vu-*-summary.json")), key=lambda p: int(re.search(rf"{TAG}-(\d+)vu", p).group(1))):
    m = re.search(rf"{TAG}-(\d+)vu-(\d{{8}}T\d{{6}})", f)
    vu, ts = int(m.group(1)), m.group(2)
    d = {k: v.get("values", {}) for k, v in json.load(open(f))["metrics"].items()}
    dur = d["http_req_duration"]
    cnt = lambda k: int(d.get(k, {}).get("count", 0))
    stats = R / f"docker-stats-{vu}vu-{ts}.csv"
    peak = {}
    for r in csv.DictReader(open(stats)):
        c = r["container"].replace("dkhp-", "").replace("-1", "")
        cpu = float(r["cpu_percent"].rstrip("%") or 0)
        peak[c] = max(peak.get(c, 0), cpu)
    total = cnt("http_reqs")
    rows.append({
        "vu": vu, "ts": ts, "rps": d["http_reqs"]["rate"], "total": total,
        "p50": dur["med"], "p95": dur["p(95)"], "p99": dur["p(99)"], "max": dur["max"],
        "c202": cnt("reg_queued_202"), "c201": cnt("reg_created_201"), "c200": cnt("reg_duplicate_200"), "c409": cnt("reg_full_409"),
        "c429": cnt("reg_ratelimited_429"), "c5xx": cnt("reg_5xx"),
        "cpu_api": max(peak.get("api1", 0), peak.get("api2", 0)), "cpu_pg": peak.get("postgres", 0),
        "cpu_nginx": peak.get("nginx", 0),
    })
out = ["| VU | Tổng req | RPS | p50 (ms) | p95 (ms) | p99 (ms) | 202 | 201 | 200 | 409 | 429 | 5xx | CPU api max % | CPU postgres max % | CPU nginx max % |",
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    out.append(f"| {r['vu']} | {r['total']} | {r['rps']:.1f} | {r['p50']:.1f} | {r['p95']:.1f} | {r['p99']:.1f} | "
               f"{r['c202']} | {r['c201']} | {r['c200']} | {r['c409']} | {r['c429']} | {r['c5xx']} | {r['cpu_api']:.0f} | {r['cpu_pg']:.0f} | {r['cpu_nginx']:.0f} |")
text = "\n".join(out)
(Path(__file__).resolve().parent.parent / "docs" / ("do-hieu-nang-bang.md" if TAG == "k6" else "do-hieu-nang-queue-bang.md")).write_text(text + "\n")
print(text)

"""Percentile http_req_duration theo method và status từ CSV gốc k6. Ghi docs/do-luong/do-hieu-nang-theo-status.md."""
import csv
import glob
import gzip
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def pct(sorted_vals, q):
    return sorted_vals[min(len(sorted_vals) - 1, int(q * len(sorted_vals)))]


out = ["# Độ trễ theo loại request (tính từ dữ liệu gốc k6)", "",
       "Nguồn: `results/<tag>-<vu>vu-<ts>.csv.gz`, metric `http_req_duration` (ms), nhóm theo method và status. Sinh bằng `tests/analyze_status.py`.",
       "Percentile gộp trong `docs/do-luong/do-hieu-nang.md` trộn cả phản hồi 429 (rất nhanh), nên bảng này mới phản ánh độ trễ từng loại.", "",
       "| Run | Loại request | Số lượng | p50 | p95 | p99 | max |", "|---|---|---|---|---|---|---|"]
files = sorted(glob.glob(str(ROOT / "results" / "k[6q]-*vu-*.csv.gz")),
               key=lambda p: (re.search(r"/(k[6q])-", p).group(1) != "k6", int(re.search(r"-(\d+)vu", p).group(1))))
for f in files:
    run = re.search(r"/((?:k6|kq)-\d+vu)-", f).group(1)
    groups = defaultdict(list)
    with gzip.open(f, "rt") as fh:
        for row in csv.DictReader(fh):
            if row["metric_name"] == "http_req_duration":
                groups[(row["method"], row["status"])].append(float(row["metric_value"]))
    for (m, st), v in sorted(groups.items()):
        v.sort()
        out.append(f"| {run} | {m} {st} | {len(v)} | {pct(v, .5):.1f} | {pct(v, .95):.1f} | {pct(v, .99):.1f} | {v[-1]:.1f} |")
(ROOT / "docs" / "do-hieu-nang-theo-status.md").write_text("\n".join(out) + "\n")
print("\n".join(out))

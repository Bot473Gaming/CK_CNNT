"""Sinh docs/do-luong/bang-kiem-thu.md từ results/kiem-thu.csv (lấy lần chạy mới nhất của mỗi KT)."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
latest = {}
for r in csv.DictReader(open(ROOT / "results" / "kiem-thu.csv")):
    latest[r["kt_id"]] = r
lines = ["# Bảng kiểm thử nghiệm thu", "",
         "Nguồn: `results/kiem-thu.csv` (bản ghi mới nhất của mỗi KT; CSV được tạo lại trước lần chạy cuối nên chỉ chứa lần chạy đó).",
         "Lệnh chạy: `pytest tests/test_kt1.py tests/test_kt2.py tests/test_kt3.py`.", "",
         "| KT | Đầu vào / thao tác | Kết quả mong đợi | Thực tế | Đạt? | Thời điểm (UTC) |", "|---|---|---|---|---|---|"]
for k, r in latest.items():
    ok = "Đạt" if r["passed"] == "PASS" else "Chưa đạt"
    lines.append(f"| {k} | {r['inputs']} | {r['expected']} | {r['actual']} | {ok} | {r['timestamp_iso']} |")
lines += ["", "KT2-naive là kiểm thử đối chứng: kết quả mong đợi là vượt chỉ tiêu, chứng minh cơ chế check-then-act có race.",
          "Thành phần phụ: `tests/test_schema.py` (ràng buộc DB), `tests/test_repo.py` (hai cơ chế ghi), `tests/test_api.py` (HTTP), `tests/test_stack.py` (nginx chia tải 2 instance)."]
(ROOT / "docs" / "do-luong" / "bang-kiem-thu.md").write_text("\n".join(lines) + "\n")
print(f"{len(latest)} KT")

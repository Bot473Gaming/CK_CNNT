"""Ghi bằng chứng kiểm thử có dấu thời gian vào results/kiem-thu.csv."""
import csv
import datetime as dt
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "results" / "kiem-thu.csv"
FIELDS = ["timestamp_iso", "kt_id", "inputs", "expected", "actual", "passed"]


def record(kt_id: str, inputs: str, expected: str, actual: str, passed: bool) -> None:
    CSV_PATH.parent.mkdir(exist_ok=True)
    new = not CSV_PATH.exists()
    with CSV_PATH.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        w.writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"),
                    kt_id, inputs, expected, actual, "PASS" if passed else "FAIL"])


def check(kt_id: str, inputs: str, expected: str, actual: str, cond: bool) -> None:
    record(kt_id, inputs, expected, actual, cond)
    assert cond, f"{kt_id}: expected {expected}; actual {actual}"

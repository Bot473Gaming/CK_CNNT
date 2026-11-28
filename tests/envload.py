"""Nạp .env ở thư mục gốc repo vào os.environ (không ghi đè biến đã có). Không cần thư viện ngoài."""
import os
from pathlib import Path


def load_env(path: Path | None = None) -> None:
    p = path or Path(__file__).resolve().parent.parent / ".env"
    if not p.is_file():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

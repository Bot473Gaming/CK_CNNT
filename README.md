# Đề 08 — Hệ thống đăng ký học phần trực tuyến

Dịch vụ đăng ký học phần mẫu cho 3.000 sinh viên: FastAPI + PostgreSQL + nginx + Docker Compose, kiểm thử nhất quán KT1–KT3, đo 3 mức tải bằng k6, giám sát Prometheus/Grafana. Dữ liệu hoàn toàn giả.

## Thành viên

| Vai trò | Họ tên | Mã SV | Phần việc | Phiếu |
|---|---|---|---|---|
| SV1 | | | Kiến trúc và giả định tải | `docs/phieu-dong-gop/SV1.md` |
| SV2 | | | Dịch vụ đăng ký mẫu | `docs/phieu-dong-gop/SV2.md` |
| SV3 | | | Lưu trữ và kiểm soát ghi | `docs/phieu-dong-gop/SV3.md` |
| SV4 | | | Tải, nhất quán, báo cáo | `docs/phieu-dong-gop/SV4.md` |

## Phiên bản

| Thành phần | Phiên bản |
|---|---|
| Docker Engine | 29.8.1 (Docker Desktop, macOS) |
| Python (máy chạy test) | 3.14.3; container dùng `python:3.12-slim` |
| Thư viện | `requirements.txt` (ghim phiên bản) |
| PostgreSQL | 16 (`postgres:16-alpine`) |
| nginx | 1.27 (`nginx:1.27-alpine`) |
| Redis | 7 (`redis:7-alpine`) |
| k6 | 0.54.0 (`grafana/k6:0.54.0`, chạy trong Docker) |
| Prometheus / Grafana | v2.54.1 / 11.2.0 |

## Dựng lại

```bash
cp .env.example .env                # đổi mật khẩu/token; compose báo lỗi nếu thiếu biến. .env nằm trong .gitignore
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
docker compose up -d --build
docker compose restart nginx        # bắt buộc nếu api bị tạo lại: nginx giữ IP cũ của api
curl -s localhost:8080/health       # chạy vài lần: phải thấy cả api1 và api2
```

Cổng (chỉ 127.0.0.1): nginx 8080, postgres 5433, grafana 3000, prometheus 9090. Xoá sạch dữ liệu: `docker compose down -v`. Role DB được tạo từ `.env` bởi `db/00-roles.sh` chỉ khi volume `pgdata` còn trống: đổi mật khẩu trong `.env` thì phải `down -v`. pytest và `tests/run_load.sh` tự đọc `.env` (`tests/envload.py`). Redis có `requirepass`; vào CLI: `docker compose exec -e REDISCLI_AUTH=<REDIS_PASSWORD> redis redis-cli`.

## Chạy kiểm thử

```bash
.venv/bin/pytest                                # toàn bộ test (cần stack đang chạy). Cảnh báo: test_health_503_when_db_down dừng rồi bật lại postgres
.venv/bin/pytest tests/test_kt1.py tests/test_kt2.py tests/test_kt3.py   # KT1–KT3, ghi results/kiem-thu.csv
.venv/bin/python tests/make_test_table.py       # sinh docs/bang-kiem-thu.md
```

## Đo tải 3 mức (100 / 500 / 1000 VU, mỗi mức 60 s)

```bash
./tests/run_load.sh 100          # atomic; kết quả trong results/
./tests/run_load.sh 500
./tests/run_load.sh 1000
MODE=queue ./tests/run_load.sh 500    # phần mở rộng: Redis queue
.venv/bin/python tests/summarize_load.py        # bảng tổng hợp (thêm tham số kq cho queue)
.venv/bin/python tests/analyze_status.py        # percentile theo loại request, từ CSV gốc
.venv/bin/python tests/exp_scale.py             # thí nghiệm: tăng instance/CPU không sửa được race (dừng/bật api2)
```

Script dừng nếu nginx không chia tải tới cả hai api. Dữ liệu gốc: `results/k6-<vu>vu-<ts>.csv.gz`, `*-summary.json`, `docker-stats-*.csv`, `consistency.csv`.

## Sao lưu

```bash
./backup/backup.sh && ./backup/restore.sh "$(ls -t backup/dumps/*.dump | head -1)"
```

## Bản đồ tài liệu

| Nội dung | File |
|---|---|
| Kế hoạch | `docs/ke-hoach.md`, `docs/superpowers/plans/2026-11-17-dang-ky-hoc-phan.md` |
| Kiến trúc, giả định, điểm nghẽn | `docs/kien-truc.md` |
| Sơ đồ (.drawio, .svg, .png) | `docs/diagrams/` (`luong-dang-ky`, `mang`, `csdl`, `race`, `grafana-load.png`) |
| Bảng IP/quyền | `docs/bang-ip-quyen.md` |
| Cơ chế ghi nhất quán | `docs/co-che-ghi.md` |
| Tính tải và suy rộng | `docs/tinh-tai.md` |
| Đo hiệu năng | `docs/do-hieu-nang.md` |
| Giải pháp quá tải | `docs/giai-phap-qua-tai.md` |
| So sánh Redis queue | `docs/so-sanh-queue.md` |
| Bảng kiểm thử | `docs/bang-kiem-thu.md`, `results/kiem-thu.csv` |
| Nhật ký lỗi | `docs/nhat-ky-loi.md` |
| Nguồn và cách dùng AI | `docs/nguon-va-ai.md` |
| Kịch bản video | `docs/video-kich-ban.md` |

## Giới hạn

Số đo chạy trên một máy, k6 và hệ thống dùng chung tài nguyên; không khẳng định khả năng chịu tải của 3.000 sinh viên thật (xem `docs/tinh-tai.md`). Mật khẩu và token nằm trong `.env` (không commit); `.env.example` chỉ có giá trị mẫu. Chưa có xác thực người dùng cuối.

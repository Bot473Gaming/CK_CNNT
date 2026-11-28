# Đề 08: Hệ thống đăng ký học phần trực tuyến

Dịch vụ đăng ký học phần mẫu cho 3.000 sinh viên: FastAPI + PostgreSQL + nginx + Docker Compose, kiểm thử nhất quán KT1–KT3, đo 3 mức tải bằng k6, giám sát Prometheus/Grafana. Dữ liệu hoàn toàn giả.

## Thông tin nhóm

- Nhóm: 12. Lớp học phần: RIPT1304-20261-03 (Nhập môn công nghệ nền tảng, học kỳ 1 năm học 2026–2027).
- Giảng viên: Nguyễn Xuân Dũng.
- Đề tài: Đề 08, Hệ thống đăng ký học phần trực tuyến.
- Hạn nộp: [THIẾU: hạn nộp].

## Thành viên

| Vai trò | Họ tên | Mã SV | Phần việc | Phiếu |
|---|---|---|---|---|
| SV1 | Nguyễn Tùng Dương | B24DCCC088 | Kiến trúc và giả định tải | `docs/ho-so/phieu-dong-gop/SV1.md` |
| SV2 | Đặng Công Minh | B24DCCC196 | Dịch vụ đăng ký mẫu | `docs/ho-so/phieu-dong-gop/SV2.md` |
| SV3 | Đào Xuân Hoàng | B24DCCC124 | Lưu trữ và kiểm soát ghi | `docs/ho-so/phieu-dong-gop/SV3.md` |
| SV4 | Nguyễn Văn Hải | B24DCCC100 | Tải, nhất quán, báo cáo | `docs/ho-so/phieu-dong-gop/SV4.md` |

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
.venv/bin/python tests/make_test_table.py       # sinh docs/do-luong/bang-kiem-thu.md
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
| Kiến trúc, giả định, điểm nghẽn | `docs/thiet-ke/kien-truc.md` |
| Sơ đồ (.drawio, .svg, .png) | `docs/thiet-ke/diagrams/` (`luong-dang-ky`, `mang`, `csdl`, `race`, `grafana-load.png`) |
| Bảng IP/quyền | `docs/thiet-ke/bang-ip-quyen.md` |
| Cơ chế ghi nhất quán | `docs/thiet-ke/co-che-ghi.md` |
| Tính tải và suy rộng | `docs/thiet-ke/tinh-tai.md` |
| Đo hiệu năng | `docs/do-luong/do-hieu-nang.md` |
| Giải pháp quá tải | `docs/thiet-ke/giai-phap-qua-tai.md` |
| So sánh Redis queue | `docs/do-luong/so-sanh-queue.md` |
| Bảng kiểm thử | `docs/do-luong/bang-kiem-thu.md`, `results/kiem-thu.csv` |
| Nguồn và cách dùng AI | `docs/ho-so/nguon-va-ai.md` |
## Vị trí minh chứng

| Minh chứng | Vị trí |
|---|---|
| KT1, KT2, KT3 (có dấu thời gian) | `results/kiem-thu.csv`, bảng `docs/do-luong/bang-kiem-thu.md`, mã `tests/test_kt1.py`, `tests/test_kt2.py`, `tests/test_kt3.py` |
| Dữ liệu đo gốc 3 mức tải (atomic) | `results/k6-<vu>vu-<ts>.csv.gz`, `-summary.json`, `.log`, `docker-stats-*.csv` |
| Dữ liệu đo gốc phần mở rộng Redis queue | `results/kq-<vu>vu-<ts>.csv.gz`, `-summary.json`, `-drain.txt` |
| Kiểm tra nhất quán sau tải | `results/consistency.csv` |
| Thí nghiệm tăng instance/CPU không sửa được race | `results/scale-vs-race.csv` |
| Sao lưu và khôi phục | `results/backup-20261117T111526.log` |
| Sơ đồ, bảng IP/quyền | `docs/thiet-ke/diagrams/`, `docs/thiet-ke/bang-ip-quyen.md` |
| Phiếu đóng góp cá nhân | `docs/ho-so/phieu-dong-gop/SV1.md` đến `SV4.md` |
| Video demo 5–7 phút | [THIẾU: tên file hoặc đường dẫn video] |

## Giới hạn

Số đo chạy trên một máy, k6 và hệ thống dùng chung tài nguyên; không khẳng định khả năng chịu tải của 3.000 sinh viên thật (xem `docs/thiet-ke/tinh-tai.md`). Mật khẩu và token nằm trong `.env` (không commit); `.env.example` chỉ có giá trị mẫu. Chưa có xác thực người dùng cuối.

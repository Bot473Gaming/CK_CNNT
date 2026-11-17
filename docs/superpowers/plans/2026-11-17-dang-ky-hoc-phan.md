# Hệ thống đăng ký học phần trực tuyến — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dựng dịch vụ đăng ký học phần mẫu có số chỗ giới hạn, chứng minh ghi nhất quán (KT1–KT3), đo 3 mức tải, kèm hồ sơ nộp bài đủ chuẩn đề 08.

**Architecture:** nginx (rate limit) phân tải sang 2 instance FastAPI, ghi vào 1 PostgreSQL. Hai cơ chế ghi cùng một interface: `naive` (check-then-act, có race) và `atomic` (INSERT có UNIQUE + `UPDATE ... WHERE seats_left > 0` trong 1 transaction). Prometheus/Grafana giám sát. k6 tạo tải, pytest kiểm nhất quán. Mở rộng tự chọn: Redis queue so với DB lock.

**Tech Stack:** Python 3.12, FastAPI, asyncpg, PostgreSQL 16, nginx 1.27, Docker Compose, k6, pytest + pytest-asyncio + httpx, Prometheus, Grafana, draw.io.

**Spec:** `docs/yeu-cau.md` (đề 08). Kế hoạch tổng quan: `docs/ke-hoach.md`.

## Global Constraints

- Báo cáo 12–18 trang nội dung chính; phụ lục cấu hình không tính trang.
- Chỉ dùng dữ liệu giả; không thuê cloud; không mua thiết bị.
- Phải có: sơ đồ hệ thống, bảng tài nguyên/IP/quyền, README (phiên bản, cách dựng lại, cách chạy kiểm thử).
- Bảng kiểm thử: đầu vào, thao tác, kết quả mong đợi, thực tế, đạt/chưa đạt, bằng chứng có dấu thời gian. Nộp dữ liệu đo gốc.
- Video demo 5–7 phút; phiếu đóng góp cá nhân (nhiệm vụ, file, bằng chứng, lỗi đã xử lý); mỗi SV có sản phẩm kỹ thuật riêng.
- Nêu nguồn mã tham khảo và cách dùng AI; SV tự giải thích và chạy lại được.
- Đo đúng 3 mức tải: 100 / 500 / 1.000 VU, mỗi mức 60 s.
- KT1: đăng ký hợp lệ giảm đúng 1 chỗ. KT2: đồng thời tranh chỗ cuối, không vượt chỉ tiêu. KT3: gửi lại cùng yêu cầu hoặc cùng SV, không tạo trùng.
- Không khẳng định kết quả local là khả năng chịu tải thật của 3.000 SV; phải ghi giới hạn suy rộng.
- Không quy đổi điểm theo rubric (chưa được giảng viên chốt).

## Review Focus

1. Cùng `student_id` gửi 50 request song song cho cùng học phần: đúng 1 bản ghi, `seats_left` giảm đúng 1.
2. `Idempotency-Key` trùng nhưng khác `student_id`: trả 422, không ghi, không trừ chỗ.
3. `course_id` hoặc `student_id` không tồn tại: trả 404, không lỗi 500.
4. Đăng ký thất bại vì hết chỗ: transaction rollback, không để lại bản ghi `registrations` mồ côi.
5. Postgres chưa sẵn sàng hoặc mất kết nối: `/health` trả 503, request đăng ký trả 503 chứ không treo.

## Phân công và hợp đồng chung

| Mã task | Chủ | Sản phẩm riêng |
|---|---|---|
| T0 | Cả nhóm | Scaffold, hợp đồng API/DB |
| T1, T2 | SV3 | `db/schema.sql`, `db/seed.sql`, `app/registration_repo.py`, `backup/*.sh` |
| T3, T4 | SV2 | `app/main.py`, `app/Dockerfile`, `docker-compose.yml`, `nginx/nginx.conf` |
| T5, T6, T7 | SV4 | `tests/test_kt*.py`, `tests/k6/load.js`, `tests/run_load.sh`, `monitoring/*` |
| T8, T9 | SV1 | `docs/tinh_tai.py`, `docs/kien-truc.md`, `docs/diagrams/*`, bảng IP/quyền |
| T10 | Cả nhóm (mỗi người phần của mình) | Báo cáo, README, bảng kiểm thử, phiếu cá nhân, video |
| T11 | SV3 + SV4 | Mở rộng Redis queue (buffer cuối) |

**Hợp đồng HTTP (chốt ở T0, mọi task theo):**
- `POST /register` body `{"student_id": int, "course_id": int}`, header tuỳ chọn `Idempotency-Key`, query `mode=atomic|naive` (mặc định `atomic`).
- Trả: `201 {"status":"CREATED","seats_left":int}`, `200 {"status":"DUPLICATE","seats_left":int}`, `409 {"status":"FULL"}`, `404 {"status":"NOT_FOUND"}`, `422 {"status":"KEY_REUSED"}` hoặc lỗi validate, `503` khi DB lỗi.
- `GET /courses/{course_id}` → `{"id","code","capacity","seats_left","registered"}`.
- `POST /admin/reset?course_id=&capacity=` → xoá registrations của học phần, đặt lại `capacity`/`seats_left`.
- `GET /health` → 200 hoặc 503. `GET /metrics` → Prometheus.

**Mạng Docker (cho bảng IP/quyền):** `edge 172.20.0.0/24` (nginx, host), `app 172.20.1.0/24` (nginx, api1, api2, redis), `data 172.20.2.0/24` (api1, api2, postgres). Cổng host: nginx 8080, postgres 5433, prometheus 9090, grafana 3000.

---

### Task 0: Scaffold và hợp đồng (cả nhóm)

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `.env.example`, `docs/hop-dong-api.md`
- Modify: `README.md` (điền tên, MSSV, phiên bản)

**Interfaces:**
- Produces: biến môi trường `DATABASE_URL`, `API_URL` (mặc định `http://localhost:8080`); hợp đồng HTTP ở trên.

- [ ] **Step 1:** Tạo `requirements.txt` ghim phiên bản: `fastapi`, `uvicorn[standard]`, `asyncpg`, `prometheus-fastapi-instrumentator`, `pytest`, `pytest-asyncio`, `httpx`. Chạy `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
- [ ] **Step 2:** `pytest.ini` với `asyncio_mode = auto`, `testpaths = tests`.
- [ ] **Step 3:** Chép phần "Hợp đồng HTTP" vào `docs/hop-dong-api.md`. Cả 4 người đọc và xác nhận.
- [ ] **Step 4:** Điền README (họ tên, MSSV, `docker --version`, `python3 --version`, `k6 version`).
- [ ] **Step 5:** Commit `docs: lock api contract and scaffold`.

---

### Task 1: Schema và dữ liệu giả (SV3)

**Files:**
- Create: `db/schema.sql`, `db/seed.sql`, `tests/test_schema.py`

**Interfaces:**
- Produces: bảng `students(id, code)`, `courses(id, code, capacity, seats_left)`, `registrations(id, student_id, course_id, idem_key, created_at)`.
- Ràng buộc: `CHECK (seats_left >= 0 AND seats_left <= capacity)`, `UNIQUE (student_id, course_id)`, `UNIQUE (idem_key)` (nullable), FK tới `students`, `courses`.
- Seed: 3.000 sinh viên (`SV00001`…`SV03000`); học phần 1 `HOT101` capacity 100; học phần 2 `LAST1` capacity 1.
- Vai trò DB: `app_rw` (SELECT, INSERT, UPDATE, DELETE trên `registrations`, UPDATE `courses`), `backup_ro` (chỉ SELECT).

- [ ] **Step 1: Viết test lỗi** trong `tests/test_schema.py`: `test_duplicate_student_course_rejected` (insert 2 lần → `asyncpg.UniqueViolationError`), `test_negative_seats_rejected` (`UPDATE seats_left=-1` → `CheckViolationError`), `test_seed_counts` (3000 students, 2 courses), `test_backup_ro_cannot_insert` (kết nối `backup_ro`, INSERT → `InsufficientPrivilegeError`).
- [ ] **Step 2:** `docker compose up -d postgres` rồi `pytest tests/test_schema.py -v`. Mong đợi FAIL (bảng chưa có).
- [ ] **Step 3:** Viết `schema.sql`, `seed.sql` (dùng `generate_series`) và mount vào `/docker-entrypoint-initdb.d/` trong compose (service postgres tạm, SV2 hoàn thiện ở T4).
- [ ] **Step 4:** `docker compose down -v && docker compose up -d postgres && pytest tests/test_schema.py -v`. Mong đợi 4 PASS.
- [ ] **Step 5:** Commit `feat(db): schema, constraints, seed, roles`.

---

### Task 2: Hai cơ chế ghi và backup (SV3)

**Files:**
- Create: `app/registration_repo.py`, `tests/test_repo.py`, `backup/backup.sh`, `backup/restore.sh`, `docs/co-che-ghi.md`

**Interfaces:**
- Consumes: schema ở T1; `asyncpg.Pool`.
- Produces (SV2 gọi các hàm này, không sửa):
```python
class RegisterStatus(str, Enum): CREATED; DUPLICATE; FULL; NOT_FOUND; KEY_REUSED
@dataclass(frozen=True)
class RegisterResult: status: RegisterStatus; seats_left: int | None
async def register_atomic(pool, student_id: int, course_id: int, idem_key: str | None) -> RegisterResult
async def register_naive(pool, student_id: int, course_id: int, idem_key: str | None, delay_ms: int = 10) -> RegisterResult
async def get_course(pool, course_id: int) -> dict | None
async def reset_course(pool, course_id: int, capacity: int) -> None
```
- `register_atomic`: trong 1 transaction: `INSERT INTO registrations ... ON CONFLICT DO NOTHING RETURNING id`; nếu có dòng, `UPDATE courses SET seats_left=seats_left-1 WHERE id=$1 AND seats_left>0 RETURNING seats_left`; nếu UPDATE không trả dòng thì rollback và trả `FULL`. Nếu INSERT bị conflict: có bản ghi `(student_id, course_id)` → `DUPLICATE`, không có → `KEY_REUSED`.
- `register_naive`: `SELECT seats_left` (nếu ≤ 0 → `FULL`), `await asyncio.sleep(delay_ms/1000)`, `INSERT`, `UPDATE courses SET seats_left=<giá trị đã đọc>-1`. Đây là cơ chế có race để làm đối chứng, không dùng ngoài demo.
- Backup: `pg_dump -Fc` ra `backup/dumps/<timestamp>.dump`; restore vào DB mới `registration_restore`, rồi so số dòng.

- [ ] **Step 1: Viết test lỗi** `tests/test_repo.py`: `test_atomic_valid_decrements_one` (capacity 5 → sau đăng ký còn 4), `test_atomic_last_seat_race_never_oversells` (course capacity 1, `asyncio.gather` 200 sinh viên khác nhau → đúng 1 `CREATED`, còn lại `FULL`, `registrations` count = 1), `test_atomic_same_student_50_parallel_single_row` (đúng 1 `CREATED`, 49 `DUPLICATE`), `test_full_rollback_leaves_no_orphan`, `test_key_reused_different_student` (→ `KEY_REUSED`, seats không đổi), `test_naive_oversells` (capacity 1, 200 song song → count registrations > 1; test này chứng minh race, đánh dấu `@pytest.mark.race`).
- [ ] **Step 2:** `pytest tests/test_repo.py -v`. Mong đợi FAIL (module chưa có).
- [ ] **Step 3:** Implement các hàm trên trong `app/registration_repo.py`.
- [ ] **Step 4:** `pytest tests/test_repo.py -v`. Mong đợi tất cả PASS, gồm cả `test_naive_oversells` (race xảy ra).
- [ ] **Step 5:** Viết `backup.sh`/`restore.sh`; chạy backup, restore, so `SELECT count(*)` hai DB, lưu log vào `results/backup-<timestamp>.log`.
- [ ] **Step 6:** Viết `docs/co-che-ghi.md`: giải thích vì sao hai request cùng đọc `seats_left=1` đều thấy còn chỗ (check-then-act), vì sao atomic `UPDATE` khoá hàng giải quyết, vì sao tăng CPU/replica không sửa được.
- [ ] **Step 7:** Commit `feat(repo): atomic and naive registration, backup scripts`.

---

### Task 3: API dịch vụ đăng ký (SV2)

**Files:**
- Create: `app/main.py`, `app/config.py`, `tests/test_api.py`

**Interfaces:**
- Consumes: hàm ở T2.
- Produces: các endpoint trong "Hợp đồng HTTP"; `create_app() -> FastAPI` trong `main.py`; pool tạo ở lifespan với `min_size=5, max_size=20`, `command_timeout=5`.

- [ ] **Step 1: Viết test lỗi** `tests/test_api.py` (httpx, `API_URL`): `test_register_created_201`, `test_register_twice_returns_200_duplicate`, `test_unknown_course_404`, `test_unknown_student_404`, `test_full_returns_409`, `test_invalid_body_422`, `test_key_reused_422`, `test_health_200`, `test_health_503_when_db_down`.
- [ ] **Step 2:** `uvicorn app.main:create_app --factory --port 8000` rồi `pytest tests/test_api.py -v`. Mong đợi FAIL.
- [ ] **Step 3:** Implement endpoint; ánh xạ `RegisterStatus` → mã HTTP; bắt `asyncpg.PostgresConnectionError` và timeout → 503; `mode=naive` chỉ hoạt động khi `ENABLE_NAIVE=1`, ngược lại 403; thêm `prometheus-fastapi-instrumentator` cho `/metrics`.
- [ ] **Step 4:** `pytest tests/test_api.py -v`. Mong đợi PASS (test `health_503` dừng container postgres rồi bật lại trong fixture).
- [ ] **Step 5:** Commit `feat(api): registration endpoints`.

---

### Task 4: Đóng gói Docker, nginx, mạng (SV2)

**Files:**
- Create: `app/Dockerfile`, `docker-compose.yml`, `nginx/nginx.conf`
- Modify: mount `db/` trong compose (từ T1)

**Interfaces:**
- Produces: `docker compose up -d --build` dựng đủ nginx, api1, api2, postgres, redis; ba mạng `edge`, `app`, `data` đúng CIDR ở phần hợp đồng; nginx `upstream` round-robin tới api1, api2; `limit_req_zone` 200 r/s, burst 100 cho `/register`, trả 429 khi vượt; `GET /health` qua nginx.

- [ ] **Step 1: Viết test lỗi** `tests/test_stack.py`: `test_two_api_instances_receive_traffic` (gọi `/health` 20 lần, header `X-Upstream` có cả `api1` lẫn `api2`), `test_postgres_not_reachable_from_edge` (`docker network inspect` cho thấy postgres chỉ ở `data`).
- [ ] **Step 2:** Chạy, mong đợi FAIL.
- [ ] **Step 3:** Viết Dockerfile (python:3.12-slim, `uvicorn --workers 2`), compose (healthcheck postgres, api `depends_on: service_healthy`, `ENABLE_NAIVE=1`, giới hạn `cpus`/`mem_limit` để đo có căn cứ), nginx conf thêm `add_header X-Upstream $upstream_addr`.
- [ ] **Step 4:** `docker compose up -d --build && pytest tests/test_stack.py tests/test_api.py -v`. Mong đợi PASS.
- [ ] **Step 5:** Commit `feat(infra): compose stack with nginx and rate limit`.

---

### Task 5: Kiểm thử nghiệm thu KT1–KT3 (SV4)

**Files:**
- Create: `tests/test_kt1.py`, `tests/test_kt2.py`, `tests/test_kt3.py`, `tests/conftest.py`, `tests/evidence.py`

**Interfaces:**
- Consumes: HTTP contract; `POST /admin/reset`.
- Produces: `evidence.record(kt_id: str, inputs: str, expected: str, actual: str, passed: bool) -> None` ghi thêm dòng vào `results/kiem-thu.csv` (cột: `timestamp_iso, kt_id, inputs, expected, actual, passed`).
- Fixture `fresh_course(capacity: int) -> int` gọi reset và trả `course_id`.

- [ ] **Step 1: Viết test (ban đầu có thể đã PASS vì API xong; xác nhận chạy được trước, rồi phá thử):** `test_kt1_valid_registration_decrements_exactly_one`; `test_kt2_concurrent_last_seat_atomic_no_oversell` (capacity 1, 500 yêu cầu song song `asyncio.gather`; assert đúng 1 phản hồi 201, `registered == 1`, `seats_left == 0`); `test_kt2_naive_mode_oversells` (cùng kịch bản `mode=naive`; assert `registered > 1` để chứng minh race); `test_kt3_same_request_twice_single_row`; `test_kt3_same_student_parallel_single_row` (50 song song).
- [ ] **Step 2:** Mỗi test gọi `evidence.record(...)` sau assert.
- [ ] **Step 3:** `pytest tests/test_kt1.py tests/test_kt2.py tests/test_kt3.py -v`. Mong đợi PASS, `results/kiem-thu.csv` có đủ dòng và timestamp.
- [ ] **Step 4:** Kiểm tra độ nhạy: tạm đổi `registration_repo.py` trong nhánh nháp để bỏ điều kiện `seats_left > 0`; `test_kt2_concurrent_last_seat_atomic_no_oversell` phải FAIL. Hoàn tác và ghi kết quả vào `docs/nhat-ky-loi.md`.
- [ ] **Step 5:** Commit `test: KT1-KT3 acceptance with timestamped evidence`.

---

### Task 6: Tạo tải 3 mức và dữ liệu đo gốc (SV4)

**Files:**
- Create: `tests/k6/load.js`, `tests/run_load.sh`, `results/.gitkeep` (giữ), `docs/do-hieu-nang.md`

**Interfaces:**
- Consumes: `POST /register`, `/admin/reset`.
- Produces: `run_load.sh <vu>` (vu ∈ 100, 500, 1000) chạy k6 60 s, ghi `results/k6-<vu>-<timestamp>.csv` (`--out csv`), `results/k6-<vu>-<timestamp>-summary.json`, `results/docker-stats-<vu>-<timestamp>.csv` (`docker stats --no-stream` mỗi 2 s).
- `load.js`: mỗi VU chọn `student_id` ngẫu nhiên 1..3000, đăng ký học phần 1 (capacity 100) rồi gọi `GET /courses/1`; threshold ghi nhận `http_req_failed` và `http_req_duration p(95)` nhưng không làm run thất bại (để thu số liệu).

- [ ] **Step 1:** Viết `load.js` và chạy thử `k6 run -e VU=10 -e DURATION=10s tests/k6/load.js`. Mong đợi: kết thúc không lỗi script, có output.
- [ ] **Step 2:** Viết `run_load.sh` (reset học phần trước mỗi mức, thu docker stats nền, kill khi xong).
- [ ] **Step 3:** Chạy lần lượt `./tests/run_load.sh 100`, `500`, `1000`. Mong đợi 3 bộ file trong `results/`.
- [ ] **Step 4:** Sau mỗi mức, chạy `tests/consistency_check.py` (đếm `registrations` của học phần 1 phải ≤ 100 và = `capacity - seats_left`); ghi kết quả vào CSV.
- [ ] **Step 5:** Lập bảng `docs/do-hieu-nang.md`: VU, RPS, p50/p95, tỷ lệ 429/5xx, CPU/RAM cao nhất, số CREATED. Ghi rõ giới hạn: chạy local trên 1 máy, k6 và hệ thống dùng chung CPU.
- [ ] **Step 6:** Commit `perf: k6 3-level load runs with raw data`.

---

### Task 7: Giám sát (SV4)

**Files:**
- Create: `monitoring/prometheus.yml`, `monitoring/grafana/dashboards/registration.json`, `monitoring/grafana/provisioning/*.yml`
- Modify: `docker-compose.yml` (thêm prometheus, grafana vào mạng `app`)

**Interfaces:**
- Consumes: `/metrics` của api1, api2.
- Produces: dashboard có 4 panel: RPS, p95 latency, tỷ lệ 5xx, số kết nối DB đang dùng (`pg_stat_activity` qua endpoint hoặc exporter nếu thêm).

- [ ] **Step 1:** Viết `prometheus.yml` scrape api1:8000, api2:8000 mỗi 5 s.
- [ ] **Step 2:** `docker compose up -d prometheus grafana`; kiểm tra `curl -s localhost:9090/api/v1/targets` có 2 target `up`.
- [ ] **Step 3:** Provision datasource và dashboard; chạy `./tests/run_load.sh 100`; chụp màn hình dashboard lưu `docs/diagrams/grafana-100vu.png` làm bằng chứng.
- [ ] **Step 4:** Commit `feat(monitoring): prometheus and grafana`.

---

### Task 8: Giả định tải và tính toán (SV1)

**Files:**
- Create: `docs/tinh_tai.py`, `tests/test_tinh_tai.py`, `docs/tinh-tai.md`

**Interfaces:**
- Produces:
```python
def requests_per_second(students: int, req_per_student: int, window_s: int) -> float
def required_instances(rps: float, rps_per_instance: float, headroom: float = 0.3) -> int
def extrapolate(measured_rps: float, measured_students_equiv: int, target_students: int) -> float
```
- Giả định phải ghi rõ trong `tinh-tai.md`: `students=3000`, `req_per_student=3` (danh sách, đăng ký, xác nhận). Kịch bản A `window_s=600`, B `window_s=30`, C: 3.000 người tranh 1 học phần (nghẽn row lock, không phải CPU).

- [ ] **Step 1: Viết test lỗi:** `test_scenario_a_is_15_rps` (`requests_per_second(3000,3,600) == 15.0`), `test_scenario_b_is_300_rps` (`== 300.0`), `test_required_instances_rounds_up` (`required_instances(300, 120) == 4` với headroom 0.3: 300×1.3/120 = 3.25 → 4).
- [ ] **Step 2:** `pytest tests/test_tinh_tai.py -v`. Mong đợi FAIL.
- [ ] **Step 3:** Implement ba hàm.
- [ ] **Step 4:** `pytest tests/test_tinh_tai.py -v`. Mong đợi PASS.
- [ ] **Step 5:** Sau T6, điền `tinh-tai.md` bằng số đo thật: RPS tối đa chấp nhận được (p95 trong ngưỡng, 0% 5xx) → `extrapolate` tới 3.000 SV, kèm đoạn "giới hạn suy rộng" (1 máy, dữ liệu giả, k6 chung tài nguyên, không có mạng thật).
- [ ] **Step 6:** Commit `docs: load assumptions and calculations`.

---

### Task 9: Kiến trúc, sơ đồ, giải pháp quá tải (SV1)

**Files:**
- Create: `docs/kien-truc.md`, `docs/diagrams/luong-dang-ky.drawio`, `docs/diagrams/mang.drawio`, `docs/diagrams/csdl.drawio` (kèm PNG xuất ra cùng tên), `docs/bang-ip-quyen.md`, `docs/giai-phap-qua-tai.md`

**Interfaces:**
- Consumes: mạng và cổng ở phần hợp đồng; vai trò DB ở T1; số đo ở T6.

- [ ] **Step 1:** Vẽ 3 sơ đồ (luồng đăng ký + điểm nghẽn đánh dấu; mạng 3 vùng; ER 3 bảng). Xuất PNG.
- [ ] **Step 2:** `bang-ip-quyen.md`: bảng thành phần (nginx, api1, api2, postgres, redis, prometheus, grafana) với mạng, IP/CIDR, cổng, quyền (vai trò DB, ai truy cập được từ đâu).
- [ ] **Step 3:** `giai-phap-qua-tai.md`: so sánh 3 phương án (chia khung giờ theo mã SV, hàng đợi, rate limit + retry/backoff), chọn 1 kèm lý do dựa trên số đo; nêu sao lưu (T2) và giám sát (T7).
- [ ] **Step 4:** `kien-truc.md`: yêu cầu, giả định, lựa chọn giải pháp, điểm nghẽn (row lock `courses`, pool kết nối, CPU api), trả lời câu chuẩn bị "vì sao hai yêu cầu cùng đọc thấy còn một chỗ vẫn gây lỗi".
- [ ] **Step 5:** Commit `docs: architecture, diagrams, overload plan`.

---

### Task 10: Hồ sơ nộp (cả nhóm)

**Files:**
- Create: `docs/bao-cao.md` (xuất PDF), `docs/bang-kiem-thu.md`, `docs/phieu-dong-gop/SV1.md` … `SV4.md`, `docs/nguon-va-ai.md`, `docs/video-kich-ban.md`
- Modify: `README.md`

- [ ] **Step 1:** README: phiên bản, dựng lại (`docker compose up -d --build`), chạy kiểm thử (`pytest`, `./tests/run_load.sh 100|500|1000`).
- [ ] **Step 2:** Báo cáo 12–18 trang theo mục: yêu cầu, giả định, kiến trúc, triển khai, kiểm thử, đánh giá, tài liệu tham khảo. Đếm trang bằng `pandoc` hoặc xuất PDF, kiểm tra trong khoảng 12–18.
- [ ] **Step 3:** `bang-kiem-thu.md` sinh từ `results/kiem-thu.csv`; đủ cột đề yêu cầu.
- [ ] **Step 4:** Mỗi SV viết phiếu cá nhân (nhiệm vụ, file tạo ra, bằng chứng, lỗi đã xử lý) và chuẩn bị trả lời trực tiếp về phần mình cộng kiến trúc chung.
- [ ] **Step 5:** Quay video 5–7 phút: dựng stack, KT1–KT3, demo race naive vs atomic, 3 mức tải, dashboard.
- [ ] **Step 6:** Chạy lại từ máy sạch theo README (`docker compose down -v` rồi làm lại) để chắc dựng lại được. Commit `docs: final submission package`, push, nộp lên driver giảng viên cung cấp.

---

### Task 11: Mở rộng tự chọn — Redis queue so với DB lock (SV3 + SV4, chỉ khi còn thời gian)

**Files:**
- Create: `app/queue_worker.py`, `tests/test_queue_kt.py`, `docs/so-sanh-queue.md`

**Interfaces:**
- Consumes: `register_atomic` làm bước ghi cuối.
- Produces: `POST /register?mode=queue` trả `202 {"ticket": str}`; `GET /tickets/{ticket}` trả trạng thái cuối; một worker tiêu thụ hàng đợi Redis tuần tự theo học phần.

- [ ] **Step 1: Viết test lỗi:** `test_queue_last_seat_no_oversell` (capacity 1, 500 yêu cầu → đúng 1 `CREATED` sau khi poll hết ticket), `test_queue_duplicate_single_row`.
- [ ] **Step 2:** Chạy, mong đợi FAIL; implement worker và endpoint; chạy lại, mong đợi PASS.
- [ ] **Step 3:** Chạy lại 3 mức tải với `mode=queue` bằng cùng `load.js`; so sánh p95, tỷ lệ lỗi, thời gian hoàn tất với `atomic` trong `docs/so-sanh-queue.md`.
- [ ] **Step 4:** Commit `feat(ext): redis queue alternative with comparison`.

---

## Self-review

- **Phủ yêu cầu đề:** luồng/tiến trình/CSDL/điểm nghẽn/2+ kịch bản (T8, T9); dịch vụ mẫu có chỗ giới hạn (T3, T4); tranh chỗ cuối + chống trùng + phân biệt với tăng CPU (T2, T5, T9); đo 3 mức, queue/khung giờ, backup, giám sát, giới hạn suy rộng (T6, T7, T8, T9); KT1–KT3 (T5); hồ sơ chung (T10); SV1–SV4 mỗi người có file riêng (bảng phân công).
- **Nhất quán tên:** `register_atomic`, `register_naive`, `RegisterStatus`, `reset_course`, `get_course` dùng thống nhất ở T2, T3, T5, T11.
- **Thay đổi so với `docs/ke-hoach.md`:** bỏ SQLAlchemy, dùng asyncpg trực tiếp để SV giải thích được từng câu SQL.
- **Điểm cần chốt trước khi chạy T6:** ngưỡng p95 chấp nhận (đề xuất 500 ms) và giới hạn `cpus`/`mem_limit` của container (đề xuất api 1 CPU/512 MB, postgres 2 CPU/1 GB).

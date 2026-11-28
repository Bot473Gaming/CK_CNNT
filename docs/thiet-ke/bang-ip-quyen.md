# Bảng tài nguyên, IP và quyền (SV1)

Toàn bộ chạy bằng Docker Compose trên một máy (project `dkhp`). IP cố định khai báo trong `docker-compose.yml` (`ipv4_address`). Gateway của mỗi mạng là địa chỉ `.1`.

## Mạng

| Mạng | CIDR | Mục đích | Ra ngoài host |
|---|---|---|---|
| edge | 172.20.0.0/24 | Điểm vào: nginx, k6 | nginx qua 127.0.0.1:8080 |
| app | 172.20.1.0/24 | nginx, api, worker, redis, prometheus | không |
| data | 172.20.2.0/24 | api, worker và PostgreSQL | postgres qua 127.0.0.1:5433 (chỉ quản trị/kiểm thử) |
| mon | 172.20.3.0/24 | prometheus, grafana | grafana 127.0.0.1:3000, prometheus 127.0.0.1:9090 |

## Thành phần

| Thành phần | Mạng và IP | Cổng | CPU / RAM | Vai trò |
|---|---|---|---|---|
| nginx 1.27 | edge .10, app .10 | 80 (host 8080) | không giới hạn | Reverse proxy, chia tải round-robin, `limit_req` 200 r/s burst 100 cho `/register`, chặn `/metrics` |
| api1 | app .11, data .11 | 8000 | 1 CPU / 512 MB | FastAPI, 1 worker, pool 5–20 kết nối |
| api2 | app .12, data .12 | 8000 | 1 CPU / 512 MB | Bản sao của api1 |
| postgres 16 | data .10 | 5432 (host 5433) | 2 CPU / 1 GB | CSDL chính, volume `pgdata` |
| worker | app .15, data .13 | không mở cổng | 1 CPU / 512 MB | Tiêu thụ hàng đợi Redis (`mode=queue`), 4 consumer, ghi bằng `register_atomic` |
| redis 7 (`requirepass`) | app .13 | 6379 | mặc định | Hàng đợi cho phần mở rộng; `appendonly yes`, volume `redisdata` |
| prometheus | app .14, mon .10 | 9090 | mặc định | Thu `/metrics` của api1, api2 mỗi 5 s |
| grafana | mon .11 | 3000 | mặc định | Dashboard (xem ẩn danh, quyền Viewer) |

## Quyền

| Chủ thể | Được phép | Không được phép |
|---|---|---|
| Sinh viên (qua nginx :8080) | `POST /register` (`mode=atomic`; `naive` chỉ bật cho demo; `queue` cho phần mở rộng), `GET /courses/{id}`, `GET /tickets/{id}`, `GET /health` | `/metrics` (404), `/admin/*` nếu thiếu `X-Admin-Token` (401) |
| Quản trị (có `X-Admin-Token`) | `POST /admin/reset` | — |
| Role DB `app_rw` (dùng bởi api) | SELECT mọi bảng; INSERT, DELETE trên `registrations`; UPDATE `courses` | DDL, ghi `students`, tạo role |
| Role DB `backup_ro` (dành cho sao lưu chỉ đọc; hiện chỉ dùng để kiểm thử quyền trong `tests/test_schema.py`, script backup dùng `postgres`) | SELECT mọi bảng | INSERT, UPDATE, DELETE |
| Role `postgres` (superuser) | Khởi tạo schema, sao lưu/khôi phục, kiểm tra nhất quán | Không dùng trong api |
| Mạng edge | Chỉ thấy nginx | Không thấy postgres (postgres chỉ ở mạng data) |

Ghi chú bảo mật (môi trường lab, dữ liệu giả): mật khẩu role, token admin, mật khẩu Redis và mật khẩu Grafana admin lấy từ `.env` (không commit; `.env.example` là mẫu), role DB tạo bởi `db/00-roles.sh`. Redis bật `requirepass`. Cổng host đều bind 127.0.0.1. Không có xác thực người dùng cuối vì ngoài phạm vi đề (xem giả định G4 trong `docs/thiet-ke/kien-truc.md`).

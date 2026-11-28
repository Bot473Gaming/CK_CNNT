# Nhật ký lỗi và xử lý

| # | Người | Lỗi | Nguyên nhân | Xử lý | Bằng chứng |
|---|---|---|---|---|---|
| 1 | SV3 | Bind mount file chưa tồn tại tạo thư mục `db/schema.sql` | Docker tạo thư mục khi nguồn mount không có | Tạo file trước khi `compose up` | commit "feat(db)" |
| 2 | SV2 | api1/api2 thoát với "database unavailable" khi khởi động | `pg_isready` qua unix socket báo healthy trong pha init, trước khi Postgres nghe TCP | Healthcheck dùng `-h 127.0.0.1`; lifespan retry 30 s | `docker-compose.yml` |
| 3 | SV4 | `test_kt2_naive_mode_oversells` thất bại ngẫu nhiên (registered=1) | Cửa sổ race 10 ms hẹp hơn độ trễ đến của request | `NAIVE_DELAY_MS=50`; chạy lại 3 lần đều PASS | `app/config.py` |
| 4 | SV4 | Kiểm tra độ nhạy KT2 | Tạm bỏ `AND seats_left > 0` trong UPDATE | Test KT2-atomic FAIL (CHECK constraint chặn, API trả 500). Hoàn tác, suite 29/29 PASS | phiên chạy 2026-11-17 |
| 5 | SV2 | Rà soát bảo mật tự động | `/admin/reset` không xác thực; cổng nginx/postgres bind 0.0.0.0; `/metrics` lộ qua nginx | Admin cần `X-Admin-Token`; bind 127.0.0.1; nginx trả 404 cho `/metrics` | `app/main.py`, `nginx/nginx.conf` |
| 6 | SV4 | Dashboard Grafana cho thấy chỉ api1 nhận tải, api2 ~0 req/s | nginx phân giải DNS một lần khi khởi động; api bị tạo lại (đổi IP) nhưng nginx không restart nên upstream api2 chết, nginx chuyển hết sang api1 | Bỏ lần đo đó; `run_load.sh` kiểm tra 30 lần `/health` phải thấy cả api1 và api2, nếu không thì dừng; `docker compose restart nginx`; đo lại 3 mức | `docs/diagrams/grafana-load.png` (đoạn 11:28–11:31 chỉ api1), `tests/run_load.sh` |
| 7 | SV2 | Prometheus đa worker trả số không nhất quán | Mỗi worker uvicorn có registry riêng; `/metrics` do worker ngẫu nhiên phục vụ | Chuyển còn 1 worker mỗi instance (đã giới hạn 1 CPU), đo lại | `app/Dockerfile` |

Giới hạn đã biết (ghi nhận, không sửa): mật khẩu/token là giá trị lab sinh ngẫu nhiên trong `.env` (không commit); `mode=naive` bật có chủ đích để demo race; `student_id` lấy từ body, không có xác thực người dùng (ngoài phạm vi đề).

# Phiếu đóng góp cá nhân SV2: Triển khai dịch vụ đăng ký mẫu
Họ tên: Đặng Công Minh  Mã SV: B24DCCC196

## Nhiệm vụ
Dịch vụ FastAPI, đóng gói Docker, nginx chia tải và giới hạn tốc độ, mạng Docker, bảo mật cơ bản.

## File tạo ra
- `app/main.py`, `app/config.py`, `app/Dockerfile`
- `docker-compose.yml`, `nginx/nginx.conf`
- `tests/test_api.py` (11 test), `tests/test_stack.py` (2 test)
- `docs/thiet-ke/hop-dong-api.md`

## Bằng chứng
- `pytest tests/test_api.py tests/test_stack.py`: PASS toàn bộ.
- `curl localhost:8080/health` luân phiên `api1`/`api2`; `curl localhost:8080/metrics` trả 404.

## Lỗi đã xử lý
- api thoát khi Postgres chưa nhận kết nối TCP: healthcheck dùng `-h 127.0.0.1`, lifespan retry.
- `/admin/reset` không xác thực: thêm `X-Admin-Token`, mặc định tắt.
- Cổng nginx/postgres bind 0.0.0.0: chuyển 127.0.0.1; `/metrics` không lộ qua nginx.
- Lỗi DB lúc tắt/khởi động trả 500: thêm `OperatorInterventionError` vào danh sách lỗi 503, `restart: unless-stopped`; ID vượt int32 trả 422.
- Nginx giữ IP cũ sau khi api tạo lại: thêm kiểm tra tiền điều kiện trong `run_load.sh`; ghi cách khắc phục (`docker compose restart nginx`).

## Câu có thể bị hỏi
- Vì sao `mode=naive` chỉ nên bật khi demo (code mặc định tắt, compose lab bật)? Vì sao 1 worker mỗi instance?
- `limit_req burst=100 nodelay` làm gì khi 500 request đến cùng lúc?

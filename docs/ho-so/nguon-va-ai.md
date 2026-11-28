# Nguồn tham khảo và cách sử dụng AI

## Nguồn tham khảo
- Tài liệu FastAPI, asyncpg, PostgreSQL 16 (Explicit Locking, `INSERT ... ON CONFLICT`, `UPDATE ... RETURNING`), nginx `ngx_http_limit_req_module`, k6, Prometheus, Grafana.
- Mã trong repo do nhóm viết lại và giải thích được; không chép nguyên một dự án có sẵn.

## Cách sử dụng AI
- Công cụ: Claude Code (trợ lý lập trình). Dùng để lập kế hoạch, sinh khung mã (API, repo, test, compose, k6), sinh script sơ đồ và soạn nháp tài liệu.
- Nhóm chịu trách nhiệm: đọc, chỉnh sửa, chạy lại toàn bộ test và tải; giải thích từng phần khi bảo vệ.
- Những chỗ AI sai và nhóm phát hiện nhờ kiểm chứng (ghi trong báo cáo, mục rủi ro kỹ thuật): nginx giữ IP cũ làm tải chỉ vào một instance; test race không ổn định; cơ chế ghi cần kiểm tra bằng cách phá thử.
- Mỗi SV phải tự chạy lại phần của mình trước buổi bảo vệ.

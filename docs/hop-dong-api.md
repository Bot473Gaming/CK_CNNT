# Hợp đồng API (đã chốt)

- `POST /register` body `{"student_id": int, "course_id": int}`; header tuỳ chọn `Idempotency-Key`; query `mode=atomic|naive|queue` (mặc định `atomic`).
- Trả: `201 {"status":"CREATED","seats_left":int}`, `200 {"status":"DUPLICATE","seats_left":int}`, `409 {"status":"FULL","seats_left":0}`, `202 {"status":"QUEUED","ticket":str}` (mode=queue), `429` (nginx vượt giới hạn tốc độ), `403` (mode=naive khi tắt), `501` (queue chưa cấu hình), `404 {"status":"NOT_FOUND"}`, `422 {"status":"KEY_REUSED"}` hoặc lỗi validate, `503` khi DB hoặc hàng đợi lỗi/đầy (body `{"detail":...}`, `{"status":"UNAVAILABLE"}` hoặc `{"status":"QUEUE_FULL"}`). `student_id`, `course_id` phải trong 1..2147483647, ngoài khoảng trả 422.
- `GET /tickets/{ticket}` -> `{"ticket","status"}` với status `PENDING`, `CREATED`, `DUPLICATE`, `FULL`, `NOT_FOUND`, `KEY_REUSED` hoặc `ERROR`; 404 nếu ticket không có.
- `GET /courses/{course_id}` -> `{"id","code","capacity","seats_left","registered"}`.
- `POST /admin/reset?course_id=&capacity=` (header `X-Admin-Token` bắt buộc, 401 nếu sai) -> xoá registrations của học phần, đặt lại `capacity`/`seats_left`.
- `GET /health` -> 200 hoặc 503. `GET /metrics` -> Prometheus.

Mạng Docker: `edge 172.20.0.0/24`, `app 172.20.1.0/24`, `data 172.20.2.0/24`, `mon 172.20.3.0/24`.
Cổng host: nginx 8080, postgres 5433, prometheus 9090, grafana 3000.

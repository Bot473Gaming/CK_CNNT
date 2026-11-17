# Kế hoạch thực thi — Đề 08: Hệ thống đăng ký học phần trực tuyến

Stack: FastAPI + PostgreSQL + Docker Compose (nginx, api x2, postgres, redis tuỳ chọn, Prometheus/Grafana). Tải: k6. Sơ đồ: draw.io. Không dùng Packet Tracer.
Nhóm 4 người. Mở rộng tự chọn: Redis queue vs DB lock (nếu còn thời gian).

## Phân việc

| SV | Vai trò | Sản phẩm riêng | Công nghệ |
|---|---|---|---|
| SV1 | Kiến trúc và giả định tải | docs/kien-truc.md, sơ đồ draw.io (luồng, mạng, DB), bảng tài nguyên/IP/quyền, tinh-tai.xlsx (2+ kịch bản, điểm nghẽn, suy rộng 3.000 SV) | draw.io, Docker network, bảng tính |
| SV2 | Dịch vụ đăng ký mẫu | app/ (POST /register, GET /courses/{id}), docker-compose.yml, Dockerfile, nginx conf, idempotency-key | FastAPI, SQLAlchemy/asyncpg, Nginx |
| SV3 | Lưu trữ và kiểm soát ghi | db/schema.sql (UNIQUE(student_id, course_id), CHECK seats >= 0), 2 cơ chế ghi (naive vs atomic UPDATE / SELECT FOR UPDATE), backup/restore pg_dump, isolation level | PostgreSQL |
| SV4 | Tạo tải, nhất quán, báo cáo | tests/k6/*.js (3 mức), tests/consistency.py (KT1-KT3), bảng kiểm thử, dữ liệu đo gốc có timestamp, Grafana, tổng hợp báo cáo | k6, Python, Prometheus/Grafana |

Quy tắc: cả 4 cùng chạy KT1-KT3 và quay video. Mỗi người điền phiếu đóng góp cá nhân. Ai cũng giải thích được kiến trúc chung.

## Giai đoạn

| Pha | Việc | Chủ trì |
|---|---|---|
| P0 | Repo, README khung, chốt schema + API contract, AI sinh skeleton | Cả nhóm |
| P1 | SV1 kiến trúc + tính tải; SV2 API chạy; SV3 schema + 2 cơ chế ghi; SV4 k6 + script KT | Song song |
| P2 | Ghép, chạy KT1-KT3, chứng minh race (naive oversell vs bản khoá đúng), so với việc chỉ tăng CPU/replica | SV2+SV3+SV4 |
| P3 | k6 100/500/1000 VU, thu CSV gốc, ghi giới hạn suy rộng | SV4, SV1 phân tích |
| P4 | Giải pháp quá tải: queue hoặc chia khung giờ, sao lưu, giám sát | SV1, SV3 |
| P5 | Báo cáo 12-18 trang, video 5-7 phút, phiếu cá nhân, ghi nguồn + cách dùng AI | Cả nhóm |
| Buffer | Mở rộng Redis queue vs DB lock, so sánh cùng số liệu | SV3 + SV4 |

## Tính tải tạm (SV1 xác nhận giả định)

- N = 3.000 SV, ~3 request/SV (xem DS, đăng ký, xác nhận) — GIẢ ĐỊNH.
- A (rải 10 phút): 3.000 x 3 / 600 s = 15 req/s.
- B (dồn 30 s): 3.000 x 3 / 30 s = 300 req/s.
- C (3.000 người tranh 1 chỗ cuối của 1 học phần): nghẽn ở row lock, không ở CPU.

## Rủi ro chấm điểm

- Bỏ Packet Tracer: bù bằng sơ đồ mạng + bảng IP/quyền rõ.
- k6 local không khẳng định chịu tải thật 3.000 SV; phải ghi giới hạn.
- Rubric chưa được giảng viên chốt: không quy đổi điểm trong báo cáo.
- Vấn đáp cá nhân 20 điểm: mọi SV phải trả lời "vì sao hai yêu cầu cùng đọc thấy còn một chỗ vẫn gây lỗi" (check-then-act race, không phải thiếu CPU).

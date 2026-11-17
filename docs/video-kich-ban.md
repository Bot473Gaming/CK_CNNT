# Kịch bản video demo (5–7 phút)

Mỗi SV nói phần của mình (xem phiếu cá nhân) và tự thao tác.

| Thời lượng | Nội dung | Ai | Lệnh/màn hình |
|---|---|---|---|
| 0:00–0:40 | Giới thiệu đề, kiến trúc, 3 giả định chính | SV1 | `docs/diagrams/luong-dang-ky.png`, `mang.png` |
| 0:40–1:30 | Dựng hệ thống, chia tải 2 instance, `/metrics` bị chặn | SV2 | `docker compose up -d --build`; `curl localhost:8080/health` nhiều lần |
| 1:30–2:30 | Schema, ràng buộc, vai trò DB; thử chèn trùng và số chỗ âm | SV3 | `psql`/`pytest tests/test_schema.py` |
| 2:30–3:30 | Race: naive vượt chỉ tiêu, atomic đúng 1 | SV3 + SV4 | `pytest tests/test_kt2.py -s`; `docs/diagrams/race.png` |
| 3:30–4:00 | KT1 và KT3 | SV4 | `pytest tests/test_kt1.py tests/test_kt3.py` |
| 4:00–5:15 | Chạy tải 100 VU trực tiếp, dashboard Grafana; trình bày bảng 3 mức | SV4 | `./tests/run_load.sh 100`; `localhost:3000`; `docs/do-hieu-nang.md` |
| 5:15–6:00 | Backup/restore, khớp số dòng | SV3 | `./backup/backup.sh`; `./backup/restore.sh <dump>` |
| 6:00–6:40 | Giới hạn suy rộng 3.000 SV, giải pháp chia khung giờ | SV1 | `docs/tinh-tai.md`, `docs/giai-phap-qua-tai.md` |

Chuẩn bị trước khi quay: `docker compose down -v && docker compose up -d --build`, đợi healthy, `docker compose restart nginx`, chạy `pytest` một lần để chắc xanh.

# Đo hiệu năng 3 mức tải (SV4)

## Điều kiện đo
- Máy: macOS, Docker Desktop (8 CPU, 7,7 GiB RAM), toàn bộ hệ thống và k6 chạy trên cùng một máy.
- Giới hạn container: api1/api2 mỗi cái 1 CPU / 512 MB; postgres 2 CPU / 1 GB; nginx giới hạn `limit_req` 200 r/s, burst 100 trên `/register`.
- Kịch bản `tests/k6/load.js`: mỗi VU lặp: `POST /register` (học phần 1, capacity 100, student ngẫu nhiên 1..3000) rồi `GET /courses/1`, nghỉ 0,5 s. Mỗi mức 60 s. Reset học phần trước mỗi mức.
- Lệnh: `./tests/run_load.sh 100|500|1000`. Dữ liệu gốc (có timestamp trong tên file và cột): `results/k6-<vu>vu-<ts>.csv.gz`, `results/k6-<vu>vu-<ts>-summary.json`, `results/docker-stats-<vu>vu-<ts>.csv`, `results/consistency.csv`.
- Bảng tổng hợp sinh bằng `tests/summarize_load.py` (xem `docs/do-hieu-nang-bang.md`).

## Kết quả

| VU | Tổng req | RPS | p50 (ms) | p95 (ms) | p99 (ms) | 201 | 200 | 409 | 429 | 5xx | CPU api max % | CPU postgres max % | CPU nginx max % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 21198 | 349.9 | 42.0 | 45.3 | 135.7 | 100 | 372 | 10127 | 0 | 0 | 45 | 39 | 19 |
| 500 | 109700 | 1810.8 | 40.8 | 44.6 | 135.5 | 100 | 381 | 11606 | 42763 | 0 | 71 | 102 | 37 |
| 1000 | 219490 | 3622.3 | 6.9 | 50.5 | 90.6 | 100 | 374 | 11614 | 97657 | 0 | 103 | 86 | 38 |

Cột 201/200/409/429/5xx chỉ đếm phản hồi của `POST /register`. Nhất quán sau mỗi mức (`results/consistency.csv`): capacity=100, seats_left=0, registered=100, dup_rows=0 — cả 3 mức đạt.

## Phân tích (tính từng bước)

Đầu vào: 60 s mỗi mức; mỗi vòng lặp gồm 2 request (POST + GET).

| Mức | Vòng lặp = Tổng req / 2 | Register bị 429 | Register được nhận = Vòng lặp − 429 | Tốc độ nhận = / 60 s |
|---|---|---|---|---|
| 100 VU | 21198 / 2 = 10599 | 0 | 10599 | 176,7 r/s |
| 500 VU | 109700 / 2 = 54850 | 42763 | 12087 | 201,5 r/s |
| 1000 VU | 219490 / 2 = 109745 | 97657 | 12088 | 201,5 r/s |

So sánh với cấu hình: giới hạn 200 r/s + burst 100 cho phép khoảng 200 + 100/60 ≈ 201,7 r/s trong 60 s. Tốc độ nhận ở 500 và 1000 VU (201,5 r/s) khớp con số này, tức là phần vượt ngưỡng bị nginx chặn bằng 429 trước khi tới API/DB.

Nhận xét:
1. Tại 100 VU (176,7 r/s đăng ký, dưới ngưỡng 200): 0 lỗi, p95 = 45,3 ms.
2. Tại 500 và 1000 VU: không có 5xx; phần dư (78% và 89% request đăng ký) bị 429. p95 của các request còn lại ổn định ở 44–51 ms vì tải vào DB bị chặn ở ~200 r/s. p50 của mức 1000 VU thấp (6,9 ms) do nhiều phản hồi 429 trả rất nhanh, không phản ánh độ trễ đăng ký thật.
3. Số bản ghi hợp lệ luôn đúng bằng capacity (100): cơ chế atomic giữ nhất quán ở cả 3 mức, kể cả khi CPU postgres chạm 102% (2 CPU cho phép tới 200%).
4. Điểm nghẽn quan sát được: ở 1000 VU CPU của api đạt 103% (giới hạn 100% mỗi instance). Mức CPU postgres 102% cho thấy DB bắt đầu bận ở 500 VU.

## Giới hạn suy rộng
- Một máy chạy cả k6, nginx, api, postgres: tài nguyên dùng chung, số đo không phải năng lực thật của hệ thống đặt trên máy riêng.
- Học phần chỉ có 100 chỗ, gần hết request nhận 409 sau những giây đầu; đường 409 (INSERT → UPDATE không có dòng → rollback) nhẹ hơn đường 201. Tải ghi hợp lệ thật thấp hơn tải request tổng.
- VU của k6 không phải sinh viên thật (không có đăng nhập, hành vi tải trang, mạng Internet, độ trễ di động).
- Rate limit 200 r/s che mất giới hạn của DB ở 500/1000 VU: chưa biết DB chịu được bao nhiêu r/s nếu bỏ giới hạn. Đây là việc chưa đo, không suy đoán.
- Vì vậy kết quả không dùng để khẳng định chịu được 3.000 SV thật; xem `docs/tinh-tai.md` cho suy rộng có điều kiện.

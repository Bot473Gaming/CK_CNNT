# Đo hiệu năng 3 mức tải (SV4)

## Điều kiện đo
- Máy: macOS, Docker Desktop (8 CPU, 7,7 GiB RAM), toàn bộ hệ thống và k6 chạy trên cùng một máy.
- Giới hạn container: api1/api2 mỗi cái 1 CPU / 512 MB (1 worker uvicorn); postgres 2 CPU / 1 GB; nginx giới hạn `limit_req` 200 r/s, burst 100 trên `/register`.
- Kịch bản `tests/k6/load.js`: mỗi VU lặp: `POST /register` (học phần 1, capacity 100, student ngẫu nhiên 1..3000) rồi `GET /courses/1`, nghỉ 0,5 s. Mỗi mức 60 s. Reset học phần trước mỗi mức.
- Lệnh: `./tests/run_load.sh 100|500|1000`. Dữ liệu gốc (có timestamp trong tên file và cột): `results/k6-<vu>vu-<ts>.csv.gz`, `results/k6-<vu>vu-<ts>-summary.json`, `results/docker-stats-<vu>vu-<ts>.csv`, `results/consistency.csv`.
- Bảng tổng hợp sinh bằng `tests/summarize_load.py` (xem `docs/do-luong/do-hieu-nang-bang.md`).

## Kết quả (lần chạy hợp lệ, cả api1 và api2 nhận tải)

| VU | Tổng req | RPS | p50 (ms) | p95 (ms) | p99 (ms) | 201 | 200 | 409 | 429 | 5xx | CPU api max % | CPU postgres max % | CPU nginx max % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 23202 | 386.0 | 5.1 | 27.5 | 43.3 | 100 | 360 | 11141 | 0 | 0 | 19 | 39 | 7 |
| 500 | 117768 | 1945.8 | 1.3 | 20.7 | 104.8 | 100 | 401 | 11580 | 46803 | 0 | 45 | 67 | 23 |
| 1000 | 219694 | 3630.5 | 1.4 | 93.9 | 444.8 | 100 | 438 | 11503 | 97806 | 0 | 136 | 99 | 91 |

Cột 201/200/409/429/5xx chỉ đếm phản hồi của `POST /register`. Nhất quán sau mỗi mức (`results/consistency.csv`): capacity=100, seats_left=0, registered=100, dup_rows=0, cả 3 mức đạt. Mã lần chạy: `k6-100vu-20261117T113145`, `k6-500vu-20261117T113252`, `k6-1000vu-20261117T113359`.

Lần chạy trước bị loại: nginx giữ IP cũ của api2 nên toàn bộ tải chỉ vào api1 (đoạn 11:28–11:31 trong `docs/thiet-ke/diagrams/grafana-load.png`, chỉ đường api1 có số liệu). Lỗi được phát hiện nhờ dashboard, xử lý bằng kiểm tra tiền điều kiện trong `run_load.sh`. Đoạn 11:32–11:35 của cùng ảnh là lần chạy hợp lệ, cả hai instance có tải.

## Phân tích (tính từng bước)

Đầu vào: 60 s mỗi mức; mỗi vòng lặp gồm 2 request (POST + GET).

| Mức | Vòng lặp = Tổng req / 2 | Register bị 429 | Register được nhận = Vòng lặp − 429 | Tốc độ nhận = / 60 s | Tỷ lệ 429 = 429 / Vòng lặp |
|---|---|---|---|---|---|
| 100 VU | 23202 / 2 = 11601 | 0 | 11601 | 193,4 r/s | 0% |
| 500 VU | 117768 / 2 = 58884 | 46803 | 12081 | 201,4 r/s | 79,5% |
| 1000 VU | 219694 / 2 = 109847 | 97806 | 12041 | 200,7 r/s | 89,0% |

So sánh với cấu hình: giới hạn 200 r/s + burst 100 cho phép khoảng 200 + 100/60 = 201,7 r/s trong 60 s. Tốc độ nhận ở 500 VU (201,4) và 1000 VU (200,7) khớp con số này: phần vượt ngưỡng bị nginx chặn bằng 429 trước khi tới API/DB. Ở 100 VU tốc độ 193,4 r/s thấp hơn ngưỡng nên không có 429.

Nhận xét:
1. 100 VU (193,4 r/s đăng ký, dưới ngưỡng): 0 lỗi; p95 gộp 27,5 ms; CPU api tối đa 19%. Theo loại request: POST 201 (100 lượt đầu, tranh 100 chỗ) p95 150,1 ms; POST 409 p95 31,1 ms; GET p95 18,0 ms.
2. 500 VU: 0 lỗi 5xx; 79,5% request đăng ký bị 429. p95 gộp 20,7 ms là số trộn với 46803 phản hồi 429 (p50 0,2 ms) nên thấp giả tạo. Theo loại (`docs/do-luong/do-hieu-nang-theo-status.md`): POST 201 p95 229,5 ms; POST 409 p95 28,3 ms, p99 106,7 ms; GET p95 45,1 ms, p99 139,1 ms.
3. 1000 VU: 0 lỗi 5xx; 89,0% bị 429. Độ trễ của các request thật sự được phục vụ tăng rõ dù nginx đã chặn phần lớn: POST 201 p95 265,2 ms; POST 409 p95 292,9 ms, p99 1206,0 ms; GET p95 192,8 ms, p99 693,5 ms (p95/p99 gộp 93,9/444,8 ms bị 429 kéo thấp). CPU nginx đạt 91% và CPU api đạt 136%. Giá trị 136% vượt giới hạn 1 CPU của container: `docker stats` lấy mẫu từng 2 s nên có thể lệch, nhóm xem đây là dấu hiệu api và nginx đã gần bão hòa chứ không phải số chính xác.
4. Số bản ghi hợp lệ luôn đúng bằng capacity (100) ở cả 3 mức: cơ chế atomic giữ nhất quán dưới tải.
5. p50 gộp rất thấp (1,3–5,1 ms) vì phần lớn phản hồi là 429/409/GET trả nhanh; p50 không phản ánh độ trễ của một lần đăng ký thành công (POST 201: p50 101,0 / 130,6 / 192,4 ms ở 100/500/1000 VU).
6. Đường commit (201) chỉ được đo trên 100 lượt mỗi mức, tất cả nằm trong khoảng 1 s đầu vì học phần chỉ có 100 chỗ. Phần lớn lượt đăng ký (96% ở 100 VU: 11141/11601) đi đường 409 nhẹ hơn.

## Giới hạn suy rộng
- Một máy chạy cả k6, nginx, api, postgres: tài nguyên dùng chung, số đo không phải năng lực thật của hệ thống đặt trên máy riêng.
- Học phần chỉ có 100 chỗ, gần hết request nhận 409 sau những giây đầu; đường 409 (INSERT → UPDATE không có dòng → rollback) nhẹ hơn đường 201. Tải ghi hợp lệ thật thấp hơn tải request tổng.
- VU của k6 không phải sinh viên thật (không có đăng nhập, hành vi tải trang, mạng Internet, độ trễ di động).
- Rate limit 200 r/s che mất giới hạn của DB ở 500/1000 VU: chưa biết DB chịu được bao nhiêu r/s nếu bỏ giới hạn. Đây là việc chưa đo, không suy đoán.
- Percentile gộp của k6 trộn các loại request; luôn đọc kèm `docs/do-luong/do-hieu-nang-theo-status.md`.
- Vì vậy kết quả không dùng để khẳng định chịu được 3.000 SV thật; xem `docs/thiet-ke/tinh-tai.md` cho suy rộng có điều kiện.

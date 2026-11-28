# Mở rộng tự chọn: Redis queue so với khoá DB (SV3 + SV4)

## Phương án thay thế
Thành phần được thay: đường ghi. Phương án gốc (`mode=atomic`): API ghi thẳng vào PostgreSQL bằng một transaction và trả kết quả cuối ngay. Phương án thay thế (`mode=queue`): API đẩy yêu cầu vào danh sách Redis `reg:queue` rồi trả `202 {ticket}`. `worker` (4 consumer, `app/queue_worker.py`) lấy từng yêu cầu và gọi chính hàm `register_atomic`. Client hỏi kết quả ở `GET /tickets/{ticket}`. Cả hai đều dùng cùng cơ chế ghi nhất quán ở DB; queue chỉ đổi chỗ xếp hàng.

## Kiểm thử nghiệm thu cho queue (`tests/test_queue_kt.py`, bằng chứng trong `results/kiem-thu.csv`)
- QUEUE-last-seat: capacity 1, 500 yêu cầu đồng thời: đúng 1 CREATED, registered = 1.
- QUEUE-duplicate: cùng một SV gửi 50 lần: đúng 1 CREATED, còn lại DUPLICATE.

## Đo cùng tiêu chí (cùng `tests/k6/load.js`, cùng 100/500/1000 VU, 60 s, `MODE=queue`)

| VU | Phương án | RPS tổng | p95 (ms) | p99 (ms) | 5xx | 429 | Đăng ký được nhận (/60 s) | Nhất quán |
|---|---|---|---|---|---|---|---|---|
| 100 | atomic | 386,0 | 27,5 | 43,3 | 0 | 0 | 11601 (193,4/s) | registered=100, đạt |
| 100 | queue | 384,2 | 26,8 | 90,1 | 0 | 0 | 11603 (193,4/s) | registered=100, đạt |
| 500 | atomic | 1945,8 | 20,7 | 104,8 | 0 | 46803 | 12081 (201,4/s) | registered=100, đạt |
| 500 | queue | 1859,2 | 62,7 | 161,2 | 0 | 44342 | 11894 (198,2/s) | registered=100, đạt |
| 1000 | atomic | 3630,5 | 93,9 | 444,8 | 0 | 97806 | 12041 (200,7/s) | registered=100, đạt |
| 1000 | queue | 3662,8 | 113,9 | 386,3 | 0 | 98865 | 12100 (201,7/s) | registered=100, đạt |

Cách tính "được nhận": vòng lặp = Tổng req / 2 (queue: 500 VU = 112472 / 2 = 56236; 1000 VU = 221930 / 2 = 110965); được nhận = vòng lặp − 429 (500 VU: 56236 − 44342 = 11894; 1000 VU: 110965 − 98865 = 12100), khớp số 202 đếm bởi k6. Thời gian xả hàng đợi sau khi tải kết thúc: 2 s (100 VU), 1 s (500 VU), 1 s (1000 VU), theo `results/kq-*-drain.txt`.

## Độ trễ theo loại request (từ dữ liệu gốc, `docs/do-luong/do-hieu-nang-theo-status.md`)

Percentile gộp trộn cả phản hồi 429 (p50 0,2 ms) nên không so sánh được giữa hai phương án (tỷ lệ 429 khác nhau). So sánh đúng là POST được nhận bởi API:

| VU | atomic: POST được nhận (201/200/409) p95 / p99 (ms) | queue: POST 202 p95 / p99 (ms) | atomic: GET p95 | queue: GET p95 |
|---|---|---|---|---|
| 100 | 409: 31,1 / 42,6 | 27,0 / 124,3 | 18,0 | 26,8 |
| 500 | 409: 28,3 / 106,7 | 55,1 / 1121,8 | 45,1 | 91,8 |
| 1000 | 409: 292,9 / 1206,0 | 69,8 / 265,2 | 192,8 | 215,1 |

## Nhận xét
1. Cả hai phương án không có lỗi 5xx và giữ đúng chỉ tiêu (registered = 100) ở cả 3 mức.
2. Ở cùng nginx `limit_req` 200 r/s, lượng đăng ký được nhận gần như bằng nhau (khoảng 200 r/s), nên DB chưa bị đẩy tới giới hạn ở cả hai phương án và hàng đợi không có cơ hội thể hiện lợi thế làm phẳng đỉnh.
3. Độ trễ POST: ở 1000 VU, queue phản hồi nhanh hơn rõ (p95 69,8 so với 292,9 ms; p99 265,2 so với 1206,0 ms) vì API chỉ đẩy vào Redis rồi trả 202. Ở 100 VU hai bên tương đương (p95 27,0 so với 31,1 ms); ở 500 VU queue chậm hơn (p95 55,1 so với 28,3 ms; p99 1121,8 so với 106,7 ms). Mỗi cấu hình chỉ chạy một lần trên máy dùng chung nên chênh lệch nhỏ có thể là nhiễu.
4. Phải đọc 202 cho đúng: nó chỉ xác nhận đã xếp hàng, chưa phải kết quả đăng ký. SV phải hỏi lại `GET /tickets/{id}`; GET đó ở queue chậm hơn atomic ở cả 3 mức.
5. Sau khi tải dừng hàng đợi hết trong khoảng 1–2 s (`results/kq-*-drain.txt`). Số này là xấp xỉ: script đo đến khi `LLEN reg:queue = 0` (cộng 1 s chờ), chưa đo đến khi mọi ticket hết `PENDING`.

## Độ bền và giới hạn của phương án queue
- Job được chuyển sang `reg:processing` bằng `BLMOVE` và chỉ bị xoá sau khi ticket có kết quả; worker khởi động lại sẽ đưa job dở dang quay lại hàng đợi (giả định chỉ một container worker). Chạy lại job đã commit là an toàn nhưng ticket khi đó có thể là DUPLICATE thay vì CREATED.
- Lỗi tạm thời của DB: job được xếp lại và thử lại sau 0,5 s; lỗi khác đặt ticket `ERROR`. Đã kiểm thử ở mức đơn vị (`tests/test_robustness.py`).
- Redis bật `appendonly yes` với volume `redisdata`; tuy vậy chưa kiểm chứng việc khôi phục sau khi Redis chết giữa chừng.
- Độ sâu hàng đợi giới hạn `QUEUE_MAX_DEPTH` (mặc định 10.000); đầy thì API trả `503 {"status":"QUEUE_FULL"}`. Ticket có TTL 600 s tính từ lúc xếp hàng.

## Kết luận
Với quy mô lab (100 chỗ, ngưỡng 200 r/s), `atomic` + `limit_req` + chia khung giờ là lựa chọn đơn giản và đủ. Queue cho POST nhanh hơn ở 1000 VU nhưng thêm Redis, worker và phải hỏi lại kết quả. Hàng đợi chỉ có lý khi tốc độ ghi vào một học phần vượt khả năng của DB; điều này chưa đo được vì nginx đã chặn trước. Kiểm chứng cần bỏ hoặc nâng `limit_req` rồi đo lại; chưa làm.

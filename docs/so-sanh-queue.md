# Mở rộng tự chọn: Redis queue so với khoá DB (SV3 + SV4)

## Phương án thay thế
Thành phần được thay: đường ghi. Phương án gốc (`mode=atomic`): API ghi thẳng vào PostgreSQL bằng một transaction và trả kết quả cuối ngay. Phương án thay thế (`mode=queue`): API đẩy yêu cầu vào danh sách Redis `reg:queue` rồi trả `202 {ticket}`; `worker` (4 consumer, `app/queue_worker.py`) lấy từng yêu cầu và gọi chính hàm `register_atomic`; client hỏi kết quả ở `GET /tickets/{ticket}`. Cả hai đều dùng cùng cơ chế ghi nhất quán ở DB; queue chỉ đổi chỗ xếp hàng.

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

Cách tính "được nhận": vòng lặp = Tổng req / 2 (queue: 500 VU = 112472 / 2 = 56236; 1000 VU = 221930 / 2 = 110965); được nhận = vòng lặp − 429 (500 VU: 56236 − 44342 = 11894; 1000 VU: 110965 − 98865 = 12100), khớp số 202 đếm bởi k6. Thời gian xả hàng đợi sau khi tải kết thúc: 2 s (100 VU), 1 s (500 VU), 1 s (1000 VU) — `results/kq-*-drain.txt`.

## Nhận xét
1. Cả hai phương án đều không có lỗi 5xx và đều giữ đúng chỉ tiêu (registered = 100) ở cả 3 mức.
2. Ở cùng nginx `limit_req` 200 r/s, lượng đăng ký được nhận gần như bằng nhau (khoảng 200 r/s), nên DB chưa bị đẩy tới giới hạn ở cả hai phương án. Vì thế hàng đợi không có cơ hội thể hiện lợi thế làm phẳng đỉnh.
3. Độ trễ không cải thiện rõ: p95 của queue cao hơn ở 100 và 500 VU (62,7 so với 20,7 ms) và ở 1000 VU (113,9 so với 93,9 ms); p99 của queue thấp hơn ở 1000 VU (386,3 so với 444,8 ms) nhưng cao hơn ở 100 và 500 VU. Mỗi cấu hình chỉ chạy một lần, chênh lệch nhỏ có thể là nhiễu của máy dùng chung; không đủ cơ sở kết luận bên nào nhanh hơn.
4. Đánh đổi chức năng: queue trả 202 chứ không trả kết quả cuối, SV phải hỏi lại ticket; thêm hai thành phần (Redis, worker) cần vận hành và giám sát.
5. Hàng đợi xử lý kịp: sau khi tải dừng chỉ mất 1–2 s để hết hàng.

## Kết luận
Với quy mô lab (100 chỗ, ngưỡng 200 r/s), giữ `atomic` + `limit_req` + chia khung giờ là lựa chọn đơn giản và đủ. Hàng đợi chỉ có lý khi tốc độ ghi vào một học phần vượt khả năng của DB; điều này chưa đo được vì nginx đã chặn trước. Để kiểm chứng cần bỏ hoặc nâng `limit_req` rồi đo lại; chưa làm.

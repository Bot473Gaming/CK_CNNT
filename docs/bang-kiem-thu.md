# Bảng kiểm thử nghiệm thu

Nguồn: `results/kiem-thu.csv` (bản ghi mới nhất của mỗi KT; toàn bộ lịch sử chạy nằm trong file CSV).
Lệnh chạy: `pytest tests/test_kt1.py tests/test_kt2.py tests/test_kt3.py`.

| KT | Đầu vào / thao tác | Kết quả mong đợi | Thực tế | Đạt? | Thời điểm (UTC) |
|---|---|---|---|---|---|
| KT1 | capacity=5; POST /register student=1 | 201, seats_left=4, registered=1 | 201, seats_left=4, registered=1 | Đạt | 2026-11-17T04:43:07.966+00:00 |
| KT2-atomic | capacity=1; 500 concurrent distinct students, mode=atomic | exactly one 201; registered=1; seats_left=0 | 201x1, 409x472, 429x27; registered=1, seats_left=0 | Đạt | 2026-11-17T04:43:09.999+00:00 |
| KT2-naive | capacity=1; 500 concurrent distinct students, mode=naive | oversell: registered > capacity (đối chứng) | 201x19, 429x0; registered=19 | Đạt | 2026-11-17T04:43:14.099+00:00 |
| KT3-retry | student=3 gửi lại cùng request + Idempotency-Key | 201 rồi 200; registered=1; seats_left=4 | 201 rồi 200; registered=1, seats_left=4 | Đạt | 2026-11-17T04:43:14.136+00:00 |
| KT3-parallel | student=9 gửi 50 request song song | 201x1, 200x49; registered=1; seats_left=9 | 201x1, 200x49; registered=1, seats_left=9 | Đạt | 2026-11-17T04:43:14.351+00:00 |
| QUEUE-last-seat | capacity=1; 500 concurrent mode=queue | mọi ticket xử lý xong; đúng 1 CREATED; registered=1 | queued=500, CREATED=1, pending=0, registered=1 | Đạt | 2026-11-17T04:43:20.033+00:00 |
| QUEUE-duplicate | student=11 gửi 50 request mode=queue | đúng 1 CREATED, còn lại DUPLICATE; registered=1 | CREATED=1, DUPLICATE=49, registered=1 | Đạt | 2026-11-17T04:43:20.368+00:00 |

KT2-naive là kiểm thử đối chứng: kết quả mong đợi là vượt chỉ tiêu, chứng minh cơ chế check-then-act có race.
Thành phần phụ: `tests/test_schema.py` (ràng buộc DB), `tests/test_repo.py` (hai cơ chế ghi), `tests/test_api.py` (HTTP), `tests/test_stack.py` (nginx chia tải 2 instance).

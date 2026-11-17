# Bảng kiểm thử nghiệm thu

Nguồn: `results/kiem-thu.csv` (bản ghi mới nhất của mỗi KT; CSV được tạo lại trước lần chạy cuối nên chỉ chứa lần chạy đó).
Lệnh chạy: `pytest tests/test_kt1.py tests/test_kt2.py tests/test_kt3.py`.

| KT | Đầu vào / thao tác | Kết quả mong đợi | Thực tế | Đạt? | Thời điểm (UTC) |
|---|---|---|---|---|---|
| KT1 | capacity=5; POST /register student=1 | 201, seats_left=4, registered=1 | 201, seats_left=4, registered=1 | Đạt | 2026-11-17T04:58:23.783+00:00 |
| KT2-atomic | capacity=1; 500 concurrent distinct students, mode=atomic | exactly one 201; registered=1; seats_left=0 | 201x1, 409x454, 429x45; registered=1, seats_left=0 | Đạt | 2026-11-17T04:58:25.723+00:00 |
| KT2-naive | capacity=1; 500 concurrent distinct students, mode=naive | oversell: registered > capacity (đối chứng) | 201x20, 429x0; registered=20 | Đạt | 2026-11-17T04:58:28.495+00:00 |
| KT3-retry | student=3 gửi lại cùng request + Idempotency-Key | 201 rồi 200; registered=1; seats_left=4 | 201 rồi 200; registered=1, seats_left=4 | Đạt | 2026-11-17T04:58:28.519+00:00 |
| KT3-parallel | student=9 gửi 50 request song song | 201x1, 200x49; registered=1; seats_left=9 | 201x1, 200x49; registered=1, seats_left=9 | Đạt | 2026-11-17T04:58:28.660+00:00 |
| QUEUE-last-seat | capacity=1; 500 concurrent mode=queue | mọi ticket xử lý xong; đúng 1 CREATED; registered=1 | queued=441, CREATED=1, pending=0, registered=1 | Đạt | 2026-11-17T04:58:33.001+00:00 |
| QUEUE-duplicate | student=11 gửi 50 request mode=queue | đúng 1 CREATED, còn lại DUPLICATE; registered=1 | CREATED=1, DUPLICATE=49, registered=1 | Đạt | 2026-11-17T04:58:33.332+00:00 |

KT2-naive là kiểm thử đối chứng: kết quả mong đợi là vượt chỉ tiêu, chứng minh cơ chế check-then-act có race.
Thành phần phụ: `tests/test_schema.py` (ràng buộc DB), `tests/test_repo.py` (hai cơ chế ghi), `tests/test_api.py` (HTTP), `tests/test_stack.py` (nginx chia tải 2 instance).

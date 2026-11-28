# Cơ chế ghi nhất quán (SV3)

## Vì sao hai yêu cầu cùng đọc thấy còn một chỗ vẫn gây lỗi
Cơ chế `naive` làm 3 bước tách rời: (1) `SELECT seats_left`, (2) nếu > 0 thì `INSERT registration`, (3) `UPDATE seats_left = <giá trị đã đọc> - 1`.
Giữa bước 1 và bước 2 có khoảng trống. Yêu cầu A và B cùng đọc `seats_left = 1` ở bước 1, cả hai cùng thấy "còn chỗ" và cùng INSERT. Kết quả: 2 bản ghi cho 1 chỗ (vượt chỉ tiêu), và UPDATE ghi đè nhau (lost update).
Đây là lỗi check-then-act (race condition), không liên quan CPU: tăng CPU/replica chỉ làm nhiều yêu cầu đến cùng lúc hơn, khả năng đua còn tăng.

## Đã đo: tăng instance hoặc CPU không sửa được race
`tests/exp_scale.py` chạy 500 yêu cầu đồng thời cho học phần 1 chỗ, 3 lần mỗi cấu hình (`results/scale-vs-race.csv`):

| Cấu hình | naive: số bản ghi (3 lần) | atomic: số bản ghi (3 lần) |
|---|---|---|
| 1 instance, 1 CPU | 20, 9, 12 | 1, 1, 1 |
| 2 instance, 1 CPU mỗi cái | 29, 9, 12 | 1, 1, 1 |
| 2 instance, 2 CPU mỗi cái | 14, 7, 13 | 1, 1, 1 |

Chỉ tiêu là 1. Naive vượt chỉ tiêu ở cả 9 lần chạy bất kể thêm instance hay CPU; atomic đúng 1 ở cả 9 lần.

## Cơ chế atomic (đúng)
Trong một transaction:
1. `INSERT INTO registrations ... ON CONFLICT DO NOTHING RETURNING id`. `UNIQUE(student_id, course_id)` và `UNIQUE(idem_key)` chặn đăng ký trùng; hai INSERT trùng khoá song song: cái sau chờ cái trước commit rồi bị bỏ qua.
2. `UPDATE courses SET seats_left = seats_left - 1 WHERE id=$1 AND seats_left > 0 RETURNING seats_left`. UPDATE khoá hàng nên các yêu cầu cùng học phần xếp hàng tuần tự; điều kiện `seats_left > 0` được đánh giá trên giá trị mới nhất. Không có dòng trả về nghĩa là hết chỗ, rollback cả INSERT (không để lại bản ghi mồ côi).
3. `CHECK (seats_left >= 0 AND seats_left <= capacity)` là lớp chặn cuối ở tầng DB.

## Đánh đổi
Mọi đăng ký của cùng một học phần phải qua một row lock, nên thông lượng của học phần "hot" bị giới hạn bởi thời gian giữ lock. Đây là điểm nghẽn thật khi 3.000 SV tranh một học phần; giải pháp: giảm thời gian giữ lock, chia khung giờ, hoặc xếp hàng (mở rộng Redis queue).

## Sao lưu
`backup/backup.sh`: `pg_dump -Fc`. `backup/restore.sh`: khôi phục vào `registration_restore` và so số dòng 3 bảng. Log mẫu: `results/backup-*.log`.

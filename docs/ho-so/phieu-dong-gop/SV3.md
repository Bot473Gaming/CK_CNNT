# Phiếu đóng góp cá nhân SV3: Cấu hình lưu trữ và kiểm soát ghi
Họ tên: Đào Xuân Hoàng  Mã SV: B24DCCC124

## Nhiệm vụ
Schema, ràng buộc, role, dữ liệu giả, hai cơ chế ghi (naive và atomic), sao lưu/khôi phục.

## File tạo ra
- `db/schema.sql`, `db/seed.sql`
- `app/registration_repo.py`
- `tests/test_schema.py` (4 test), `tests/test_repo.py` (7 test)
- `backup/backup.sh`, `backup/restore.sh`, `docs/thiet-ke/co-che-ghi.md`
- (Mở rộng) `app/queue_worker.py`, chế độ `mode=queue` trong `app/main.py`, `docs/do-luong/so-sanh-queue.md`

## Bằng chứng
- `pytest tests/test_schema.py tests/test_repo.py`: PASS toàn bộ, gồm `test_naive_oversells` (race xảy ra) và `test_atomic_last_seat_race_never_oversells` (200 song song, đúng 1 thành công).
- `results/backup-*.log`: 3 bảng khớp số dòng sau khôi phục.

## Lỗi đã xử lý
- Docker tạo thư mục thay vì file khi mount file chưa tồn tại: tạo file trước khi chạy.
- Kiểm tra độ nhạy: bỏ `AND seats_left > 0` làm KT2 thất bại; `CHECK` của DB chặn số âm (API trả 500), chứng minh cả hai lớp bảo vệ có tác dụng.

- Worker queue mất job khi crash: chuyển sang `BLMOVE` + ack bằng `LREM`, retry lỗi tạm thời, Redis `appendonly`.

## Câu có thể bị hỏi
- Vì sao INSERT trước rồi UPDATE sau? Đổi thứ tự thì sao?
- Nếu `seats_left > 0` nhưng hai transaction cùng UPDATE, ai thắng? (khoá hàng, yêu cầu sau thấy giá trị mới)
- `idem_key` dùng để làm gì? Khi key trùng nhưng khác SV thì sao? (KEY_REUSED)

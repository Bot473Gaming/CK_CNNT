# Phiếu đóng góp cá nhân SV4: Tạo tải, kiểm tra nhất quán và báo cáo
Họ tên: Nguyễn Văn Hải  Mã SV: B24DCCC100

## Nhiệm vụ
Kiểm thử nghiệm thu KT1–KT3, tạo tải 3 mức, thu số liệu gốc, kiểm tra nhất quán, giám sát, tổng hợp báo cáo.

## File tạo ra
- `tests/test_kt1.py`, `tests/test_kt2.py`, `tests/test_kt3.py`, `tests/evidence.py`, `tests/conftest.py`
- `tests/k6/load.js`, `tests/run_load.sh`, `tests/consistency_check.py`, `tests/summarize_load.py`
- `monitoring/prometheus.yml`, `monitoring/grafana/*`
- `docs/do-luong/do-hieu-nang.md`, `docs/do-luong/bang-kiem-thu.md`
- (Mở rộng) `tests/test_queue_kt.py`, `MODE=queue ./tests/run_load.sh`, `results/kq-*`, `docs/do-luong/do-hieu-nang-queue-bang.md`

## Bằng chứng
- `results/kiem-thu.csv` (timestamp, KT, đầu vào, mong đợi, thực tế, đạt/chưa đạt).
- `results/k6-<vu>vu-<ts>.csv.gz`, `*-summary.json`, `docker-stats-*.csv`, `consistency.csv` cho 100/500/1000 VU.
- `docs/thiet-ke/diagrams/grafana-load.png`.

## Lỗi đã xử lý
- Test naive oversell thất bại ngẫu nhiên vì cửa sổ race quá hẹp: tăng `NAIVE_DELAY_MS` lên 50, chạy lại 3 lần.
- Dữ liệu k6 1000 VU nặng 290 MB: nén gzip, bỏ file thô khỏi git.
- Dashboard cho thấy api2 không nhận tải: tìm ra nginx giữ IP cũ, bỏ số đo, thêm kiểm tra tiền điều kiện, chạy lại cả 3 mức.

## Câu có thể bị hỏi
- Vì sao p50 ở 1000 VU thấp hơn 100 VU? (nhiều phản hồi 429 trả rất nhanh)
- Số đo này có suy ra được 3.000 SV thật không? Vì sao không?

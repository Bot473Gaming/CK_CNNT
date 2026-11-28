# Phiếu đóng góp cá nhân SV1: Thiết kế kiến trúc và giả định tải
Họ tên: Nguyễn Tùng Dương  Mã SV: B24DCCC088

## Nhiệm vụ
Thiết kế kiến trúc, đặt giả định tải, tính 2+ kịch bản đồng thời, xác định điểm nghẽn, đề xuất giải pháp quá tải, bảng IP/quyền, suy rộng 3.000 SV.

## File tạo ra
- `docs/thiet-ke/kien-truc.md`, `docs/thiet-ke/tinh_tai.py`, `tests/test_tinh_tai.py`, `docs/thiet-ke/tinh-tai.md`
- `docs/thiet-ke/diagrams/gen.py` và 4 sơ đồ: `luong-dang-ky`, `mang`, `csdl`, `race` (.drawio, .svg, .png)
- `docs/thiet-ke/bang-ip-quyen.md`, `docs/thiet-ke/giai-phap-qua-tai.md`

## Bằng chứng
- `pytest tests/test_tinh_tai.py`: 5 test PASS (kịch bản A = 15,0 req/s; B = 300,0 req/s; `required_instances(300,120) = 4`).
- Bảng suy rộng có điều kiện trong `docs/thiet-ke/tinh-tai.md` dùng số đo thật từ `results/`.

## Lỗi đã xử lý
- Sơ đồ bị cắt khi xuất PNG bằng công cụ hệ thống: xuất bằng trình duyệt theo đúng kích thước SVG.
- Chữ tràn khung trong sơ đồ race: rút gọn nội dung, tăng cỡ khung.
- Phát hiện nginx giữ IP cũ của api2 làm toàn bộ tải rơi vào api1 (xem mục rủi ro kỹ thuật trong báo cáo): xác định ảnh hưởng đến số đo, yêu cầu chạy lại.

## Câu có thể bị hỏi
- Vì sao chọn kịch bản B (30 s) và hệ số 3 request/SV? Nếu 5 request/SV thì tải đổi thế nào? (3000×5/30 = 500 req/s)
- Số đo local khác gì hệ thống thật?

# Kiến trúc và giả định (SV1)

## 1. Yêu cầu
- Hệ thống đăng ký học phần cho 3.000 sinh viên, tập trung đợt đăng ký đầu giờ.
- Học phần có số chỗ giới hạn; không vượt chỉ tiêu, không đăng ký trùng.
- Phân tích máy chủ, tiến trình xử lý, kết nối mạng, lưu trữ; đề xuất giảm quá tải.
- Môi trường: dữ liệu giả, một máy, không cloud.

## 2. Giả định
| Mã | Giả định | Lý do và rủi ro |
|---|---|---|
| G1 | 3.000 SV, mỗi SV ~3 request: xem danh sách, đăng ký, xác nhận | Tự đặt; nếu SV bấm lại nhiều lần, tải thật cao hơn |
| G2 | Kịch bản A: rải 10 phút; B: dồn trong 30 giây; C: 3.000 SV tranh 1 học phần | Bao hai thái cực của "đầu giờ" |
| G3 | Một học phần hot có 100 chỗ; học phần "chỗ cuối" có 1 chỗ | Dùng cho kiểm thử KT2 |
| G4 | Không đăng nhập; `student_id` lấy từ body | Ngoài phạm vi đề; ghi là giới hạn |
| G5 | Một PostgreSQL primary, không replica | Đủ cho quy mô lab; đơn giản hóa phân tích ghi |

## 3. Kiến trúc
Xem `docs/thiet-ke/diagrams/mang.png` (mạng), `docs/thiet-ke/diagrams/luong-dang-ky.png` (luồng), `docs/thiet-ke/diagrams/csdl.png` (ER), `docs/thiet-ke/diagrams/race.png` (race).

Thành phần: nginx (chia tải, giới hạn tốc độ) -> 2 instance FastAPI (mỗi cái 1 worker, pool 5–20 kết nối) -> 1 PostgreSQL. Prometheus + Grafana giám sát; redis dành cho phần mở rộng. Mật khẩu và token lấy từ `.env`, Redis yêu cầu mật khẩu, nginx chỉ khởi động sau khi hai api qua healthcheck.

Tiến trình xử lý một request đăng ký: nginx nhận và kiểm `limit_req`; chọn api theo round-robin; FastAPI validate body; mượn một kết nối từ pool; mở transaction; INSERT vào `registrations` (UNIQUE chặn trùng); UPDATE `courses` với điều kiện `seats_left > 0`; COMMIT hoặc ROLLBACK; trả mã HTTP (201, 200, 409, 404, 422; thêm 429 từ nginx, 503 khi DB lỗi, 202 ở chế độ queue).

## 4. Lựa chọn giải pháp
| Quyết định | Chọn | Thay thế đã xét | Lý do |
|---|---|---|---|
| Đảm bảo không vượt chỉ tiêu | `UPDATE ... WHERE seats_left > 0` trong transaction | `SELECT FOR UPDATE`; khoá ứng dụng; Redis | Một câu lệnh, ít vòng đi về, dễ giải thích; `CHECK` ở DB là lớp cuối |
| Chống trùng | `UNIQUE(student_id, course_id)` + `UNIQUE(idem_key)` | Kiểm tra trước ở ứng dụng | Chỉ ràng buộc ở DB mới an toàn khi đồng thời |
| Giảm quá tải | `limit_req` + chia khung giờ (`docs/thiet-ke/giai-phap-qua-tai.md`) | Chỉ tăng số instance | Tăng instance không xử lý row lock |
| Triển khai | Docker Compose | Packet Tracer | Có thể chạy và đo thật; sơ đồ mạng + bảng IP/quyền thay cho mô hình PT |

## 5. Điểm nghẽn
| # | Điểm nghẽn | Dấu hiệu | Biện pháp |
|---|---|---|---|
| 1 | nginx giới hạn tốc độ, CPU nginx | 429 tăng | Chia khung giờ; tăng ngưỡng nếu DB còn dư |
| 2 | CPU api (1 core/instance), pool 20 kết nối | CPU api ~100%, p95 tăng | Thêm instance, tăng pool trong giới hạn `max_connections` |
| 3 | Row lock trên `courses` | Các ghi cùng học phần xếp hàng | Giữ transaction ngắn; hàng đợi; chia khung giờ |
| 4 | IOPS ghi/fsync của PostgreSQL | Độ trễ commit tăng | Đĩa nhanh hơn, nhóm ghi (xa hơn phạm vi lab) |

## 6. Trả lời câu chuẩn bị: "Vì sao hai yêu cầu cùng đọc thấy còn một chỗ có thể gây lỗi?"
Vì đọc và ghi là hai bước tách rời (check-then-act). Hai yêu cầu A, B cùng đọc `seats_left = 1` trước khi bên nào ghi, nên cả hai cho rằng còn chỗ và cùng đăng ký thành công: 2 bản ghi cho 1 chỗ. Sơ đồ: `docs/thiet-ke/diagrams/race.png`. Bằng chứng chạy thật: `results/kiem-thu.csv`, dòng KT2-naive (registered > capacity) và KT2-atomic (đúng 1). Cách sửa là gộp kiểm tra và ghi thành một thao tác nguyên tử (`UPDATE ... WHERE seats_left > 0`) nên hàng bị khoá, yêu cầu sau thấy giá trị mới. Tăng CPU hay thêm instance không sửa được vì lỗi nằm ở thứ tự thao tác trên dữ liệu chung, không ở sức tính toán.

# Giả định tải, tính toán và suy rộng (SV1)

Công cụ: `docs/thiet-ke/tinh_tai.py` (có test `tests/test_tinh_tai.py`). Số đo lấy từ `docs/do-luong/do-hieu-nang.md`.

## 1. Đầu vào (giả định)
| Tham số | Giá trị | Ghi chú |
|---|---|---|
| Số sinh viên N | 3.000 | Đề bài |
| Request mỗi SV | 3 (xem danh sách, đăng ký, xác nhận) | Giả định G1, tự đặt |
| Cửa sổ kịch bản A | 600 s | Rải đều 10 phút |
| Cửa sổ kịch bản B | 30 s | Dồn đầu giờ |

## 2. Kịch bản đồng thời
| Kịch bản | Công thức | Kết quả |
|---|---|---|
| A (rải 10 phút) | 3.000 × 3 / 600 s | 15,0 req/s |
| B (dồn 30 giây) | 3.000 × 3 / 30 s | 300,0 req/s (trong đó đăng ký 3.000 / 30 = 100 req/s) |
| B' (nhạy cảm: 5 request/SV) | 3.000 × 5 / 30 s | 500,0 req/s |
| C (3.000 SV tranh 1 học phần) | cùng cửa sổ 30 s | khoảng 100 yêu cầu đăng ký/s dồn vào một hàng `courses`; nghẽn ở row lock, không ở CPU |

## 3. So với số đo
Đo ở 100 VU, 2 instance, 0 lỗi 5xx, 0 lỗi 429: 386,0 req/s, p95 27,5 ms, CPU api tối đa 19%.

1. Mỗi sinh viên ở kịch bản B phát 3 / 30 = 0,1 req/s. Mỗi VU của k6 phát 386,0 / 100 = 3,86 req/s, gấp 3,86 / 0,1 = 38,6 lần.
2. Tải đã đo không lỗi (386,0 req/s) tương đương nhu cầu của 386,0 / 0,1 = 3.860 sinh viên ở cường độ kịch bản B.
3. Tỷ lệ so với kịch bản B: 386,0 / 300 = 1,29. Về số request/giây, tải B nằm trong vùng đã đo với dư khoảng 29%, nhưng xem giới hạn của phép so sánh ở mục 3a.
4. Đăng ký ở B là 100 req/s, thấp hơn ngưỡng `limit_req` 200 r/s nên không bị 429.
5. Số instance theo `required_instances(300, 193)`: lấy năng lực mỗi instance tối thiểu là 386,0 / 2 = 193 req/s (cận dưới, vì CPU api mới 19%); 300 × (1 + 0,3) / 193 = 2,02, làm tròn lên 3 instance. Số đo thực tế cho thấy 2 instance đủ ở vùng 386 req/s, nên 3 là mức dự phòng, chưa được kiểm chứng ở tải cao hơn.

## 3a. Giới hạn của phép so sánh
- Lần đo 100 VU chỉ có 100 lần commit thành công (201), tất cả trong khoảng 1 s đầu; 11141 / 11601 = 96% lượt đăng ký đi đường 409 (INSERT, UPDATE không có dòng, rollback), nhẹ hơn đường commit.
- Kịch bản B cần khoảng 3.000 lần ghi thành công trong 30 s (100 lần/s), nên đường commit chưa bao giờ được đo ở tốc độ ổn định đó. Kết luận "B nằm trong vùng đã đo" chỉ đúng với tải request/giây ở đường nhẹ.
- Để khẳng định cho đường commit cần chạy lại với capacity ≥ 3.000 hoặc nhiều học phần; chưa làm.
- Độ trễ POST 201 đã đo: p95 150,1 ms ở 100 VU (`docs/do-luong/do-hieu-nang-theo-status.md`).

## 4. Suy rộng có điều kiện tới 3.000 SV
`extrapolate(386,0; 100; 3.000)` = 386,0 × 3.000 / 100 = 11.580 req/s. Đây là trường hợp cực đoan: mọi SV thao tác liên tục như một VU (3,86 req/s mỗi người). Con số này gấp 11.580 / 3.630,5 = 3,2 lần mức cao nhất đã phục vụ ở 1.000 VU (3.630,5 req/s, trong đó 89% đăng ký bị 429, p99 444,8 ms). Vì vậy:

- Kịch bản A và B: về số request/giây nằm trong vùng đã đo, nhưng đường commit chưa được đo ở tốc độ B (xem 3a) và còn phụ thuộc giả định G1; kết luận chỉ là khả năng, chưa phải bằng chứng.
- Trường hợp mọi SV bấm liên tục: không có số đo hỗ trợ, và đây là điều hệ thống không chứng minh được; biện pháp phải dựa vào `limit_req` và chia khung giờ (`docs/thiet-ke/giai-phap-qua-tai.md`).

## 5. Giới hạn suy rộng
- Một máy chạy cả k6, nginx, api, postgres: tài nguyên dùng chung; số đo không phải năng lực của máy chủ riêng.
- Chưa đo giới hạn thật của DB: ở 500/1000 VU nginx chặn còn khoảng 200 r/s đăng ký, nên không biết DB chịu được bao nhiêu nếu bỏ ngưỡng.
- Học phần chỉ 100 chỗ nên phần lớn lượt đăng ký đi đường 409 (rollback), nhẹ hơn đường thành công.
- VU không phải người dùng thật: không có đăng nhập, trình duyệt, mạng Internet, độ trễ di động.
- Hệ số 3 request/SV là giả định; nếu SV bấm lại nhiều lần, tải thật cao hơn (B' cho 500 req/s).
- Packet Tracer và Docker không dùng để khẳng định độ phủ mạng hoặc thông lượng thực tế.

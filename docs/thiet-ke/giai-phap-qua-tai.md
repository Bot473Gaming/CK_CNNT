# Giải pháp hạn chế quá tải (SV1, SV3)

## Vấn đề
Đầu giờ đăng ký, nhiều sinh viên cùng gửi request. Hai nguồn nghẽn khác nhau:
1. Nghẽn thông lượng chung (CPU nginx/api, pool kết nối, IOPS ghi).
2. Nghẽn tranh chấp trên một học phần "hot": mọi ghi qua một row lock của `courses`.
Tăng CPU/replica chỉ xử lý được nghẽn loại 1, không sửa lỗi nhất quán và không làm row lock nhanh hơn. Đã đo: cơ chế check-then-act vẫn bán vượt chỗ ở cả 1 instance, 2 instance và 2 instance × 2 CPU (`docs/thiet-ke/co-che-ghi.md`, `results/scale-vs-race.csv`).

## Ba phương án

| Phương án | Cách làm | Ưu | Nhược |
|---|---|---|---|
| A. Giới hạn tốc độ + retry/backoff | nginx `limit_req`, trả 429, client thử lại sau | Đã triển khai; bảo vệ DB tức thì; đơn giản | SV bị từ chối phải thử lại, trải nghiệm kém; không công bằng giữa SV |
| B. Chia khung giờ theo mã SV | Cho phép đăng ký theo nhóm (ví dụ MSSV chia 6 nhóm, mỗi nhóm một khung 10 phút) | Giảm đỉnh tải về nguồn: 3.000 SV thành 500 SV mỗi khung; rất rẻ | Cần quy định nghiệp vụ; SV nhóm muộn có thể hết chỗ |
| C. Hàng đợi (Redis) | API nhận yêu cầu, trả 202 kèm ticket, worker ghi tuần tự | Làm phẳng đỉnh, công bằng theo thứ tự đến | Thêm thành phần, độ trễ, cần hạ tầng; phức tạp (xem phần mở rộng) |

## Lựa chọn
Chọn **A + B**: giữ `limit_req` làm lưới an toàn (đã đo ở `docs/do-luong/do-hieu-nang.md`) và áp dụng chia khung giờ như biện pháp chính. Lý do dựa trên số đo: ở mức 500 và 1.000 VU, 79,5% và 89,0% request đăng ký bị 429 và không có 5xx, nghĩa là hệ thống tự bảo vệ nhưng từ chối nhiều SV. Phần được phục vụ vẫn chậm đi rõ ở 1.000 VU (GET p95 45,1 ms ở 500 VU lên 192,8 ms; POST 409 p95 28,3 lên 292,9 ms; `docs/do-luong/do-hieu-nang-theo-status.md`). Chia khung giờ giảm tải đến trước khi chạm ngưỡng đó. Hàng đợi (C) là phần mở rộng tự chọn (đã thực hiện và đo, xem `docs/do-luong/so-sanh-queue.md`).

## Lưu ý về `limit_req`
`limit_req_zone` khoá theo `$binary_remote_addr` (IP client). Nếu sinh viên đi qua NAT của trường, tất cả dùng chung một IP và chung một hạn mức 200 r/s; khi triển khai thật cần khoá theo định danh khác hoặc đặt hạn mức theo IP nguồn thực.

## Sao lưu
`backup/backup.sh` (pg_dump -Fc) và `backup/restore.sh` (khôi phục vào `registration_restore`, so số dòng 3 bảng). Chạy mẫu (`results/backup-*.log`) cho thấy số dòng khớp (MATCH). Đề xuất vận hành: dump trước giờ mở đăng ký và ngay sau khi đóng; giữ volume `pgdata`.

## Giám sát
Prometheus thu `/metrics` của api mỗi 5 s; dashboard Grafana có 4 panel: RPS, p95, tỷ lệ 5xx, số kết nối DB đang dùng (`docs/thiet-ke/diagrams/grafana-load.png`). Ngưỡng cảnh báo đề xuất: p95 > 500 ms trong 1 phút, 5xx > 0, pool dùng > 80% (16/20), tỷ lệ 429 > 10%.

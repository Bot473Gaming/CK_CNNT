---
title: "Thiết kế hệ thống đăng ký học phần trực tuyến"
subtitle: "Đề 08 — Báo cáo cuối kỳ"
---

**Nhóm:** 4 sinh viên (SV1–SV4; họ tên và mã sinh viên điền trong `README.md`)  
**Mã nguồn và dữ liệu:** thư mục dự án, `README.md` hướng dẫn dựng lại và chạy kiểm thử.

# 1. Mở đầu và yêu cầu

## 1.1. Bài toán

Một trường đại học có 3.000 sinh viên mở đăng ký học phần. Trong vài phút đầu giờ, rất nhiều sinh viên cùng gửi yêu cầu, trong khi mỗi học phần chỉ có số chỗ giới hạn. Báo cáo này thiết kế và kiểm chứng một phương án hạ tầng CNTT cho tình huống đó: phân tích máy chủ, tiến trình xử lý yêu cầu, kết nối mạng và lưu trữ dữ liệu; dựng một dịch vụ đăng ký mẫu; chứng minh ghi nhất quán khi tranh chỗ cuối; đo ba mức tải; đề xuất giải pháp hạn chế quá tải và nêu rõ giới hạn khi suy rộng.

Phạm vi theo phiếu giao đề 08: tập trung xử lý đợt đăng ký đầu giờ, không triển khai nghiệp vụ hoàn chỉnh, chỉ dùng dữ liệu giả và môi trường được phép (một máy cá nhân, Docker).

## 1.2. Yêu cầu

| Mã | Yêu cầu | Nguồn |
|---|---|---|
| R1 | Thiết kế luồng đăng ký, tiến trình xử lý, cơ sở dữ liệu và điểm nghẽn; tính ít nhất 2 kịch bản đồng thời | Phiếu đề 08, mục 2.1 |
| R2 | Dựng dịch vụ đăng ký mẫu cho học phần có số chỗ giới hạn, giải thích được | Mục 2.2 |
| R3 | Nhiều yêu cầu tranh chỗ cuối; ghi nhất quán, chống đăng ký trùng; phân biệt với việc chỉ tăng CPU | Mục 2.3 |
| R4 | Đo 3 mức tải; đề xuất xếp hàng hoặc chia khung giờ, sao lưu, giám sát; nêu giới hạn suy rộng tới 3.000 sinh viên | Mục 2.4 |
| KT1 | Đăng ký hợp lệ làm giảm đúng một chỗ | Mục 3 |
| KT2 | Gửi đồng thời nhiều yêu cầu cho chỗ cuối: không vượt chỉ tiêu | Mục 3 |
| KT3 | Gửi lại cùng yêu cầu hoặc cùng sinh viên: không tạo đăng ký trùng | Mục 3 |
| H1 | Hồ sơ: sơ đồ hệ thống, bảng tài nguyên/IP/quyền, cấu hình và mã nguồn, README, bảng kiểm thử có bằng chứng và dữ liệu đo gốc, video, phiếu cá nhân | Hồ sơ chung |

## 1.3. Phân công

| Vai trò | Phần việc | Sản phẩm kỹ thuật riêng |
|---|---|---|
| SV1 | Kiến trúc và giả định tải | `docs/kien-truc.md`, `docs/tinh_tai.py` kèm test, 4 sơ đồ (.drawio/.svg/.png), bảng IP/quyền, phương án quá tải |
| SV2 | Dịch vụ đăng ký mẫu | `app/main.py`, `app/Dockerfile`, `docker-compose.yml`, `nginx/nginx.conf`, `tests/test_api.py`, `tests/test_stack.py` |
| SV3 | Lưu trữ và kiểm soát ghi | `db/schema.sql`, `db/seed.sql`, `app/registration_repo.py`, `app/queue_worker.py`, `backup/*.sh`, `tests/test_schema.py`, `tests/test_repo.py` |
| SV4 | Tạo tải, kiểm tra nhất quán, báo cáo | `tests/test_kt*.py`, `tests/k6/load.js`, `tests/run_load.sh`, `tests/consistency_check.py`, `monitoring/`, `tests/analyze_status.py`, `tests/exp_scale.py` |

Cả bốn thành viên cùng chạy KT1–KT3 và tham gia quay video; không ai chỉ làm báo cáo hay slide.

# 2. Giả định

| Mã | Giả định | Lý do và rủi ro |
|---|---|---|
| G1 | 3.000 sinh viên, mỗi người gửi khoảng 3 request: xem danh sách, đăng ký, xác nhận | Tự đặt. Nếu sinh viên bấm lại nhiều lần, tải thật cao hơn |
| G2 | Kịch bản A: đăng ký rải trong 10 phút. Kịch bản B: dồn trong 30 giây. Kịch bản C: 3.000 sinh viên cùng tranh một học phần | Bao hai thái cực của "đầu giờ" |
| G3 | Học phần "nóng" có 100 chỗ; học phần "chỗ cuối" có 1 chỗ | Dùng cho đo tải và KT2 |
| G4 | Không có đăng nhập; `student_id` lấy từ nội dung yêu cầu | Ngoài phạm vi đề; ghi là giới hạn |
| G5 | Một máy chủ PostgreSQL (không replica) | Đủ cho quy mô thí nghiệm, đơn giản hóa phân tích ghi |
| G6 | Mọi thành phần chạy trên một máy (Docker Compose) | Đề không bắt buộc mua thiết bị hay thuê cloud |

Packet Tracer không được dùng. Nhóm thay bằng sơ đồ mạng, bảng IP/CIDR/quyền và hệ thống Docker chạy thật, vì đề cho phép "file .pkt nếu cần" và hệ thống chạy thật cho phép đo và kiểm thử trực tiếp. Theo quy tắc của đề, kết quả đo trên máy cá nhân không được dùng để khẳng định thông lượng thực tế hay khả năng chịu tải của hệ thống thật.

# 3. Kiến trúc

## 3.1. Thành phần và mạng

![Sơ đồ mạng và phân vùng Docker](diagrams/mang.png){width=95%}

Hệ thống gồm các thành phần sau, chạy trong bốn mạng Docker tách biệt:

- **nginx 1.27** (mạng edge và app): điểm vào duy nhất, chia tải round-robin cho hai api, giới hạn tốc độ `limit_req` 200 r/s, burst 100 cho `/register`, chặn `/metrics`.
- **api1, api2** (FastAPI, mỗi cái 1 worker, 1 CPU, 512 MB, pool 5–20 kết nối): kiểm tra dữ liệu vào, gọi hàm ghi, trả mã HTTP.
- **postgres 16** (chỉ ở mạng data, 2 CPU, 1 GB): lưu `students`, `courses`, `registrations`; hai vai trò `app_rw` (ghi nghiệp vụ) và `backup_ro` (chỉ đọc).
- **redis 7 và worker**: hàng đợi cho phần mở rộng (mục 9).
- **prometheus, grafana** (mạng mon): thu `/metrics` mỗi 5 giây và hiển thị bảng điều khiển.

Địa chỉ IP cố định, cổng và quyền từng thành phần ghi trong `docs/bang-ip-quyen.md` (phụ lục). Điểm quan trọng về quyền: sinh viên chỉ đi qua nginx; Postgres không có trong mạng edge nên không thể truy cập trực tiếp từ điểm vào; `/admin/reset` cần header `X-Admin-Token`; mọi cổng host bind vào 127.0.0.1.

## 3.2. Tiến trình xử lý một yêu cầu đăng ký

![Luồng đăng ký học phần và các điểm nghẽn](diagrams/luong-dang-ky.png){width=85%}

Một yêu cầu `POST /register` đi qua các bước: (1) nginx kiểm `limit_req`, vượt ngưỡng thì trả 429 và không tới API; (2) nginx chọn một api; (3) FastAPI kiểm tra nội dung (số nguyên dương trong khoảng int32); (4) mượn một kết nối từ pool; (5) mở transaction; (6) `INSERT INTO registrations ... ON CONFLICT DO NOTHING`: khóa UNIQUE chặn đăng ký trùng và khóa UNIQUE trên khóa idempotency chặn gửi lại; (7) `UPDATE courses SET seats_left = seats_left - 1 WHERE id = ? AND seats_left > 0 RETURNING seats_left`; (8) có một dòng trả về thì COMMIT và trả 201, không có thì ROLLBACK và trả 409.

## 3.3. Cơ sở dữ liệu

![Mô hình dữ liệu](diagrams/csdl.png){width=90%}

Ba bảng; ràng buộc làm nhiệm vụ cuối cùng bảo vệ tính đúng: `UNIQUE(student_id, course_id)`, `UNIQUE(idem_key)`, `CHECK (0 <= seats_left AND seats_left <= capacity)`, khóa ngoại tới `students` và `courses`. Dù ứng dụng có lỗi, cơ sở dữ liệu vẫn từ chối bản ghi trùng hoặc số chỗ âm.

## 3.4. Điểm nghẽn

| # | Điểm nghẽn | Dấu hiệu | Biện pháp |
|---|---|---|---|
| 1 | nginx: giới hạn tốc độ, CPU | 429 tăng | Chia khung giờ; chỉnh ngưỡng nếu DB còn dư |
| 2 | CPU của api (1 core mỗi instance), pool 20 kết nối | CPU api gần 100%, độ trễ tăng | Thêm instance, tăng pool trong giới hạn `max_connections` |
| 3 | Khóa hàng `courses` của học phần nóng | Các ghi cùng học phần xếp hàng | Giữ transaction ngắn; hàng đợi; chia khung giờ |
| 4 | IOPS ghi và fsync của PostgreSQL | Độ trễ commit tăng | Đĩa nhanh hơn, gộp ghi (ngoài phạm vi thí nghiệm) |

## 3.5. Lựa chọn giải pháp

| Quyết định | Chọn | Phương án đã xét | Lý do |
|---|---|---|---|
| Không vượt chỉ tiêu | `UPDATE ... WHERE seats_left > 0` trong transaction | `SELECT FOR UPDATE`; khóa ở ứng dụng; Redis | Một câu lệnh, ít vòng đi về, dễ giải thích; `CHECK` ở DB là lớp cuối |
| Chống trùng | `UNIQUE` ở DB + khóa idempotency | Kiểm tra trước ở ứng dụng | Chỉ ràng buộc ở DB mới an toàn khi đồng thời |
| Giảm quá tải | `limit_req` kết hợp chia khung giờ (mục 7) | Chỉ thêm instance | Thêm instance không làm khóa hàng nhanh hơn |
| Triển khai | Docker Compose | Packet Tracer | Chạy và đo thật được |

# 4. Triển khai

## 4.1. Dịch vụ và đóng gói

Dịch vụ viết bằng FastAPI với `asyncpg` (không dùng ORM để mỗi câu SQL đều giải thích được). Điểm cần chú ý khi giải thích:

- Mỗi instance chạy **một** worker uvicorn. Lý do: thư viện Prometheus giữ bộ đếm theo từng tiến trình, nên với nhiều worker thì `/metrics` trả số không nhất quán; đồng thời container bị giới hạn 1 CPU nên thêm worker không tăng thông lượng.
- Mọi truy vấn qua `asyncio.wait_for` với thời hạn 5 giây; lỗi kết nối, lỗi hết thời hạn và lỗi "máy chủ DB đang tắt/khởi động" được ánh xạ thành 503 chứ không treo hay trả 500.
- Chế độ `mode=naive` (đối chứng, có race) chỉ bật cho demo thông qua `ENABLE_NAIVE`. `POST /admin/reset` mặc định tắt và cần token.
- `docker-compose.yml` đặt giới hạn CPU/bộ nhớ cho từng dịch vụ, `restart: unless-stopped`, kiểm tra sức khỏe Postgres qua TCP và IP tĩnh cho mọi thành phần.

## 4.2. Cơ chế ghi nhất quán

Hai cơ chế cùng một giao diện (`register_atomic`, `register_naive`):

**naive (check-then-act).** Đọc `seats_left`; nếu lớn hơn 0 thì (sau một khoảng chờ 50 ms để mở rộng cửa sổ race) `INSERT`, rồi `UPDATE seats_left = <giá trị đã đọc> − 1`. Hai yêu cầu A và B cùng đọc `seats_left = 1` trước khi bên nào ghi, nên cả hai thấy "còn chỗ" và cả hai đăng ký thành công: hai bản ghi cho một chỗ, kèm lost update.

![Vì sao hai yêu cầu cùng đọc thấy còn một chỗ vẫn gây lỗi](diagrams/race.png){width=95%}

**atomic (đúng).** Trong một transaction: `INSERT ... ON CONFLICT DO NOTHING`; nếu chèn được thì `UPDATE ... WHERE seats_left > 0 RETURNING`. `UPDATE` khóa hàng của học phần nên các yêu cầu cùng học phần xếp hàng tuần tự; yêu cầu sau thấy giá trị đã commit của yêu cầu trước. Không có dòng trả về nghĩa là hết chỗ, transaction rollback nên không để lại bản ghi mồ côi. Nếu `INSERT` bị bỏ qua vì xung đột thì phân loại: có bản ghi của chính cặp (sinh viên, học phần) thì trả `DUPLICATE`; ngược lại khóa idempotency đã dùng cho yêu cầu khác nên trả `KEY_REUSED` (HTTP 422).

**Trả lời câu chuẩn bị.** "Vì sao hai yêu cầu cùng đọc thấy còn một chỗ có thể gây lỗi?" Vì đọc và ghi là hai bước tách rời; khoảng trống giữa chúng cho phép nhiều yêu cầu cùng quyết định dựa trên một giá trị đã cũ. Cách sửa là gộp kiểm tra và ghi thành một thao tác nguyên tử ở nơi giữ dữ liệu. Lỗi nằm ở thứ tự thao tác trên dữ liệu chung, không phải thiếu sức tính toán, nên tăng CPU hay thêm instance không sửa được (mục 5.3 có số đo).

## 4.3. Lưu trữ, sao lưu và khôi phục

`backup/backup.sh` chạy `pg_dump -Fc` ra tệp có dấu thời gian; `backup/restore.sh` khôi phục vào cơ sở dữ liệu `registration_restore` rồi so số dòng ba bảng với bản gốc. Lần chạy ghi trong `results/backup-*.log`: `students` 3000/3000, `courses` 2/2, `registrations` 0/0, cả ba MATCH. Đề xuất vận hành: sao lưu ngay trước giờ mở đăng ký và ngay sau khi đóng.

## 4.4. Giám sát

Prometheus thu `/metrics` của api1 và api2 mỗi 5 giây. Bảng điều khiển Grafana có bốn bảng: số request/giây, p95, tỷ lệ 5xx và số kết nối DB đang dùng. Ngưỡng cảnh báo đề xuất: p95 trên 500 ms trong 1 phút, có 5xx, pool dùng trên 80% (16/20), tỷ lệ 429 trên 10%.

![Bảng điều khiển Grafana khi chạy tải. Đoạn 11:28–11:31 chỉ có api1 nhận tải (lần đo lỗi bị loại, xem mục 6.3); đoạn 11:32–11:35 là lần đo hợp lệ, cả hai instance có tải](diagrams/grafana-load.png){width=100%}

# 5. Kiểm thử

## 5.1. Kiểm thử nghiệm thu KT1–KT3

Các kiểm thử chạy qua nginx (`pytest tests/test_kt1.py tests/test_kt2.py tests/test_kt3.py`) và ghi một dòng bằng chứng có dấu thời gian vào `results/kiem-thu.csv`. Kết quả lần chạy cuối (lần chạy trước cho số khác ở các dòng có 429 và dòng naive vì tải đồng thời không tất định; kết luận không đổi):

| KT | Đầu vào / thao tác | Mong đợi | Thực tế | Kết quả |
|---|---|---|---|---|
| KT1 | Học phần 5 chỗ; sinh viên 1 đăng ký | 201; còn 4 chỗ; 1 bản ghi | 201; còn 4; 1 bản ghi | Đạt |
| KT2 (atomic) | 1 chỗ; 500 sinh viên khác nhau gửi đồng thời | Đúng một 201; 1 bản ghi; còn 0 | 201×1, 409×454, 429×45; 1 bản ghi; còn 0 | Đạt |
| KT2 (naive, đối chứng) | Cùng kịch bản, `mode=naive` | Vượt chỉ tiêu | 201×20; 20 bản ghi cho 1 chỗ | Đạt (chứng minh race) |
| KT3 (gửi lại) | Sinh viên 3 gửi lại cùng yêu cầu và khóa idempotency | 201 rồi 200; 1 bản ghi | 201 rồi 200; 1 bản ghi; còn 4 | Đạt |
| KT3 (song song) | Sinh viên 9 gửi 50 yêu cầu song song | 201×1, 200×49 | 201×1, 200×49; còn 9 | Đạt |

Bảng đầy đủ kèm thời điểm (UTC) nằm ở `docs/bang-kiem-thu.md`. Ngoài ra bộ kiểm thử gồm `tests/test_schema.py` (ràng buộc DB và quyền), `tests/test_repo.py` (hai cơ chế ghi, 200 yêu cầu đồng thời, 50 yêu cầu cùng sinh viên, rollback không để mồ côi, khóa idempotency dùng lại), `tests/test_api.py` (mã HTTP, 503 khi DB tắt), `tests/test_stack.py` (nginx thật sự chia tải hai instance, Postgres không nằm ở mạng edge), `tests/test_robustness.py` (lỗi DB khi tắt/khởi động, ID vượt int32, hàng đợi đầy, worker lỗi tạm thời).

## 5.2. Kiểm tra độ nhạy

Để chắc rằng KT2 thật sự bắt được lỗi, nhóm tạm bỏ điều kiện `AND seats_left > 0` trong câu `UPDATE`. KT2 (atomic) thất bại (ràng buộc `CHECK` của DB chặn số chỗ âm nên API trả 500, `docs/nhat-ky-loi.md` mục 4). Hoàn tác thì bộ kiểm thử xanh trở lại. Hai lớp bảo vệ (điều kiện trong câu lệnh và `CHECK`) đều có tác dụng.

## 5.3. Tăng instance hoặc CPU không sửa được race

Thí nghiệm `tests/exp_scale.py` chạy 500 yêu cầu đồng thời cho học phần 1 chỗ, ba lần mỗi cấu hình (dữ liệu `results/scale-vs-race.csv`):

| Cấu hình | naive: số bản ghi (3 lần) | atomic: số bản ghi (3 lần) |
|---|---|---|
| 1 instance, 1 CPU | 20, 9, 12 | 1, 1, 1 |
| 2 instance, 1 CPU mỗi cái | 29, 9, 12 | 1, 1, 1 |
| 2 instance, 2 CPU mỗi cái | 14, 7, 13 | 1, 1, 1 |

Chỉ tiêu là 1. Cơ chế naive vượt chỉ tiêu ở cả chín lần chạy, bất kể thêm instance hay CPU; atomic đúng một ở cả chín lần. Đây là bằng chứng số cho yêu cầu "phân biệt với việc chỉ tăng CPU".

# 6. Đo tải

## 6.1. Điều kiện đo

Máy macOS với Docker Desktop (8 CPU, 7,7 GiB RAM); k6 và toàn bộ hệ thống chạy trên cùng một máy. Kịch bản `tests/k6/load.js`: mỗi người dùng ảo (VU) lặp `POST /register` (học phần 1 với 100 chỗ, sinh viên ngẫu nhiên 1..3000) rồi `GET /courses/1`, nghỉ 0,5 giây. Ba mức: 100, 500 và 1.000 VU, mỗi mức 60 giây, học phần được đặt lại trước mỗi mức. Lệnh: `./tests/run_load.sh <vu>`. Script từ chối chạy nếu nginx không chia tải tới cả hai api.

## 6.2. Kết quả

| VU | Tổng request | Request/giây | p95 gộp (ms) | 201 | 409 | 429 | 5xx | CPU api tối đa % |
|---|---|---|---|---|---|---|---|---|
| 100 | 23.202 | 386,0 | 27,5 | 100 | 11.141 | 0 | 0 | 19 |
| 500 | 117.768 | 1.945,8 | 20,7 | 100 | 11.580 | 46.803 | 0 | 45 |
| 1.000 | 219.694 | 3.630,5 | 93,9 | 100 | 11.503 | 97.806 | 0 | 136 |

Cột 201/409/429/5xx chỉ đếm phản hồi của `POST /register`. Ở cả ba mức, sau khi chạy xong: sức chứa 100, còn lại 0, đã đăng ký 100, không có bản ghi trùng (`results/consistency.csv`).

**Tính từng bước.** Mỗi vòng lặp gồm 2 request. Vòng lặp = tổng request / 2. Request đăng ký được nhận = vòng lặp − số 429. Tốc độ nhận = đó / 60 giây.

| Mức | Vòng lặp | 429 | Được nhận | Tốc độ nhận | Tỷ lệ 429 |
|---|---|---|---|---|---|
| 100 VU | 11.601 | 0 | 11.601 | 193,4 r/s | 0% |
| 500 VU | 58.884 | 46.803 | 12.081 | 201,4 r/s | 79,5% |
| 1.000 VU | 109.847 | 97.806 | 12.041 | 200,7 r/s | 89,0% |

Giới hạn cấu hình (200 r/s, burst 100) cho phép khoảng 200 + 100/60 = 201,7 r/s trong 60 giây. Tốc độ nhận ở 500 và 1.000 VU (201,4 và 200,7 r/s) khớp con số này: phần vượt ngưỡng bị nginx chặn trước khi tới api và cơ sở dữ liệu.

**Độ trễ theo loại request.** Percentile gộp của k6 trộn cả phản hồi 429 (p50 0,2 ms), nên thấp giả tạo. Theo loại (`docs/do-hieu-nang-theo-status.md`, tính từ dữ liệu gốc):

| Mức | POST 201 p95 (ms) | POST 409 p95 / p99 (ms) | GET p95 / p99 (ms) |
|---|---|---|---|
| 100 VU | 150,1 | 31,1 / 42,6 | 18,0 / 31,9 |
| 500 VU | 229,5 | 28,3 / 106,7 | 45,1 / 139,1 |
| 1.000 VU | 265,2 | 292,9 / 1206,0 | 192,8 / 693,5 |

**Nhận xét.** (1) Không có lỗi 5xx ở cả ba mức và số bản ghi luôn đúng bằng sức chứa: cơ chế atomic giữ nhất quán dưới tải. (2) Ở 1.000 VU, dù nginx đã chặn 89% yêu cầu đăng ký, độ trễ của phần được phục vụ tăng rõ: GET p95 từ 45,1 lên 192,8 ms, POST 409 p99 lên hơn 1,2 giây. CPU nginx đạt 91% và CPU api đạt 136%; giá trị 136% vượt giới hạn 1 CPU của container vì `docker stats` lấy mẫu mỗi 2 giây, nên chỉ nên đọc là dấu hiệu gần bão hòa. (3) Đường commit (201) chỉ có 100 lượt mỗi mức, đều ở giây đầu, vì học phần chỉ có 100 chỗ; phần lớn lượt đăng ký (96% ở 100 VU) đi đường 409 nhẹ hơn.

## 6.3. Lần đo bị loại và bài học

Lần đo đầu tiên bị loại. Bảng điều khiển Grafana cho thấy api2 gần như không nhận request. Nguyên nhân: nginx phân giải tên máy một lần khi khởi động; api bị tạo lại và đổi địa chỉ nhưng nginx không khởi động lại, nên upstream api2 chết và nginx chuyển hết sang api1. Cách xử lý: bỏ số đo đó, thêm kiểm tra tiền điều kiện trong `run_load.sh` (gọi `/health` 30 lần, phải thấy cả api1 và api2), đặt IP tĩnh cho mọi container và đo lại cả ba mức. Số liệu trong báo cáo là của lần đo lại.

## 6.4. Giới hạn của số đo

- Một máy chạy cả k6, nginx, api, Postgres: tài nguyên dùng chung; không phải năng lực của máy chủ riêng.
- Ở 500 và 1.000 VU, nginx chặn còn khoảng 200 r/s đăng ký, nên chưa biết giới hạn thật của cơ sở dữ liệu nếu bỏ ngưỡng. Nhóm không suy đoán số này.
- VU không phải người dùng thật: không có đăng nhập, trình duyệt, mạng Internet hay độ trễ di động.
- Mỗi cấu hình chỉ chạy một lần; chênh lệch nhỏ có thể là nhiễu.

# 7. Giải pháp hạn chế quá tải

Có hai loại nghẽn khác nhau: nghẽn thông lượng chung (CPU nginx/api, pool kết nối, IOPS ghi) và nghẽn tranh chấp trên học phần nóng (mọi ghi qua một khóa hàng). Thêm instance chỉ xử lý loại thứ nhất.

| Phương án | Cách làm | Ưu | Nhược |
|---|---|---|---|
| A. Giới hạn tốc độ và thử lại | nginx `limit_req`, trả 429, client thử lại | Đã triển khai; bảo vệ DB tức thì | Sinh viên bị từ chối phải thử lại; không công bằng |
| B. Chia khung giờ theo mã sinh viên | Mỗi nhóm một khung 10 phút | Giảm đỉnh tải tại nguồn; rất rẻ | Cần quy định nghiệp vụ; nhóm muộn có thể hết chỗ |
| C. Hàng đợi (Redis) | API nhận yêu cầu, worker ghi tuần tự | Làm phẳng đỉnh, công bằng theo thứ tự đến | Thêm thành phần, phải hỏi lại kết quả |

**Chọn A kết hợp B.** Số đo ủng hộ lựa chọn này: ở 500 và 1.000 VU, 79,5% và 89,0% yêu cầu đăng ký bị 429 mà không có 5xx, tức hệ thống tự bảo vệ nhưng từ chối nhiều sinh viên; phần được phục vụ vẫn chậm đi rõ ở 1.000 VU. Chia khung giờ giảm tải trước khi chạm ngưỡng đó. Phương án C đã được thực hiện và đo (mục 9). Một lưu ý khi triển khai thật: `limit_req` khóa theo địa chỉ IP nguồn, nên nếu sinh viên đi qua NAT của trường thì cả trường dùng chung một hạn mức.

**Sao lưu và giám sát** theo mục 4.3 và 4.4.

# 8. Tính tải và suy rộng tới 3.000 sinh viên

## 8.1. Hai kịch bản đồng thời

| Kịch bản | Công thức | Kết quả |
|---|---|---|
| A (rải 10 phút) | 3.000 × 3 / 600 s | 15,0 request/giây |
| B (dồn 30 giây) | 3.000 × 3 / 30 s | 300,0 request/giây, trong đó đăng ký 3.000 / 30 = 100 request/giây |
| B' (nhạy cảm: 5 request mỗi sinh viên) | 3.000 × 5 / 30 s | 500,0 request/giây |
| C (3.000 sinh viên tranh 1 học phần) | cùng cửa sổ 30 s | khoảng 100 yêu cầu đăng ký/giây dồn vào một hàng `courses`; nghẽn ở khóa hàng, không ở CPU |

Các hàm tính nằm ở `docs/tinh_tai.py` và có kiểm thử (`tests/test_tinh_tai.py`).

## 8.2. So với số đo và suy rộng có điều kiện

Ở 100 VU (hai instance, không lỗi, không 429) hệ thống phục vụ 386,0 request/giây với CPU api tối đa 19%. Mỗi sinh viên ở kịch bản B phát 3 / 30 = 0,1 request/giây, trong khi mỗi VU phát 386,0 / 100 = 3,86 request/giây, gấp 38,6 lần. Tải đã đo tương đương nhu cầu của 386,0 / 0,1 = 3.860 sinh viên ở cường độ kịch bản B; tỷ lệ so với B là 386,0 / 300 = 1,29. Số instance theo `required_instances(300, 193)` với năng lực tối thiểu mỗi instance 386,0 / 2 = 193 request/giây: 300 × 1,3 / 193 = 2,02, làm tròn lên 3 (mức dự phòng; số đo cho thấy 2 instance đủ ở vùng 386 request/giây).

Giới hạn của phép so sánh: lần đo 100 VU chỉ có 100 lần commit, tất cả ở giây đầu, và 96% lượt đăng ký đi đường 409 nhẹ hơn. Kịch bản B cần khoảng 3.000 lần ghi thành công trong 30 giây; đường commit chưa bao giờ được đo ở tốc độ ổn định đó. Vì vậy kết luận "B nằm trong vùng đã đo" chỉ đúng với số request/giây ở đường nhẹ và chỉ là khả năng, không phải bằng chứng. Suy rộng tuyến tính cực đoan (mọi sinh viên thao tác như một VU) cho 386,0 × 3.000 / 100 = 11.580 request/giây, gấp 3,2 lần mức cao nhất đã phục vụ (3.630,5 request/giây ở 1.000 VU); không có số đo hỗ trợ trường hợp này, nên biện pháp phải dựa vào giới hạn tốc độ và chia khung giờ.

# 9. Phần mở rộng tự chọn: hàng đợi Redis so với khóa DB

Thành phần được thay là đường ghi. Phương án gốc (`atomic`): API ghi thẳng vào Postgres và trả kết quả cuối. Phương án thay thế (`queue`): API đẩy yêu cầu vào danh sách Redis rồi trả 202 kèm phiếu (ticket); worker lấy từng yêu cầu và gọi cùng hàm `register_atomic`; client hỏi kết quả ở `GET /tickets/{id}`. Phiếu 202 chỉ xác nhận đã xếp hàng, chưa phải kết quả đăng ký.

Kiểm thử nghiệm thu cho queue (`tests/test_queue_kt.py`): 500 yêu cầu đồng thời cho 1 chỗ cho đúng một CREATED; một sinh viên gửi 50 lần cho đúng một CREATED còn lại DUPLICATE. Cả hai đạt.

Đo cùng tiêu chí (cùng `load.js`, cùng ba mức, `MODE=queue`):

| VU | Phương án | Request/giây | 5xx | 429 | Đăng ký được nhận | Nhất quán |
|---|---|---|---|---|---|---|
| 100 | atomic | 386,0 | 0 | 0 | 11.601 | 100/100, đạt |
| 100 | queue | 384,2 | 0 | 0 | 11.603 | 100/100, đạt |
| 500 | atomic | 1.945,8 | 0 | 46.803 | 12.081 | 100/100, đạt |
| 500 | queue | 1.859,2 | 0 | 44.342 | 11.894 | 100/100, đạt |
| 1.000 | atomic | 3.630,5 | 0 | 97.806 | 12.041 | 100/100, đạt |
| 1.000 | queue | 3.662,8 | 0 | 98.865 | 12.100 | 100/100, đạt |

Độ trễ của POST được API nhận (từ dữ liệu gốc): ở 1.000 VU queue nhanh hơn rõ (p95 69,8 ms so với 292,9 ms của POST 409; p99 265,2 so với 1.206,0 ms); ở 100 VU hai bên tương đương (27,0 so với 31,1 ms); ở 500 VU queue chậm hơn (55,1 so với 28,3 ms). GET kết quả ở queue chậm hơn atomic ở cả ba mức. Sau khi tải dừng, hàng đợi hết trong khoảng 1–2 giây (số xấp xỉ). Về độ bền, job được chuyển sang danh sách `processing` và chỉ xóa sau khi có kết quả, lỗi tạm thời của DB được xếp lại, hàng đợi có giới hạn độ sâu và Redis bật `appendonly`; chưa kiểm chứng khôi phục khi Redis chết giữa chừng.

**Kết luận mở rộng.** Ở quy mô thí nghiệm, nginx chặn còn khoảng 200 r/s nên DB chưa bị đẩy tới giới hạn ở cả hai phương án, và lượng đăng ký được nhận gần như bằng nhau. Atomic kết hợp giới hạn tốc độ và chia khung giờ đơn giản và đủ; queue chỉ có lý khi tốc độ ghi vào một học phần vượt khả năng của DB, điều chưa đo được. Kiểm chứng cần bỏ hoặc nâng `limit_req` rồi đo lại; nhóm chưa làm.

# 10. Đánh giá

**Đã chứng minh được (bằng dữ liệu chạy lại được).** Cơ chế atomic không vượt chỉ tiêu và không tạo trùng trong KT1–KT3, trong 500 yêu cầu đồng thời, và ở cả ba mức tải. Cơ chế naive bán vượt chỗ ở cả chín lần thí nghiệm, kể cả khi thêm instance hoặc CPU. Sao lưu và khôi phục cho số dòng khớp. Nginx chia tải thật sự tới hai instance (có kiểm thử và có kiểm tra tiền điều kiện trước mỗi lần đo).

**Chưa chứng minh được.** Khả năng chịu tải của 3.000 sinh viên thật; giới hạn thật của Postgres (bị giới hạn tốc độ che); đường commit ở tốc độ ổn định cao; khôi phục hàng đợi khi Redis chết giữa chừng.

**Hạn chế của thiết kế.** Không có xác thực người dùng cuối (G4); mật khẩu role và token quản trị mặc định nằm trong kho mã cho môi trường thí nghiệm; chỉ một Postgres, không replica; mọi ghi vào học phần nóng đi qua một khóa hàng.

**Rủi ro kỹ thuật đã gặp.** Danh sách lỗi và cách xử lý nằm ở `docs/nhat-ky-loi.md`: bind mount tạo thư mục thay vì tệp; Postgres báo sẵn sàng trước khi nhận kết nối TCP; test race không ổn định khi cửa sổ race quá hẹp; Prometheus nhiều worker; nginx giữ địa chỉ IP cũ; lỗi DB khi tắt trả 500; ID vượt int32 trả 500; worker mất job khi sập.

# 11. Tài liệu tham khảo và cách dùng AI

- PostgreSQL 16 Documentation: Explicit Locking; `INSERT ... ON CONFLICT`; `UPDATE ... RETURNING`; Transaction Isolation.
- FastAPI, asyncpg, redis-py (asyncio), nginx `ngx_http_limit_req_module` và `ngx_http_upstream_module`, Prometheus, Grafana, Grafana k6.
- Docker Compose specification (mạng, `ipv4_address`, `healthcheck`, giới hạn tài nguyên).

**Cách dùng AI.** Nhóm dùng Claude Code để lập kế hoạch, sinh khung mã (API, hàm ghi, kiểm thử, compose, kịch bản k6, script sinh sơ đồ) và soạn nháp tài liệu. Toàn bộ mã được chạy lại và kiểm tra bằng kiểm thử và số đo; mọi phát hiện sai sót của bản sinh đầu tiên (nginx giữ IP cũ, bản đo bị loại, test race không ổn định, lỗi 500 khi DB tắt, worker mất job, nhận xét độ trễ dựa trên percentile gộp) được ghi trong `docs/nhat-ky-loi.md` và phần đánh giá. Mỗi thành viên phải tự chạy lại phần của mình và giải thích được trước giảng viên. Phiên bản và cách dựng lại ở `README.md`; phiếu đóng góp cá nhân ở `docs/phieu-dong-gop/`.

\newpage

# Phụ lục: cấu hình và mã chính (không tính vào giới hạn trang)


## docker-compose.yml

```yaml
name: dkhp
x-api: &api
  build: {context: ., dockerfile: app/Dockerfile}
  environment: &api-env
    DATABASE_URL: postgresql://app_rw:app_rw_pw@postgres:5432/registration
    ENABLE_NAIVE: "1"
    ENABLE_ADMIN: "1"
    ADMIN_TOKEN: ${ADMIN_TOKEN:-lab-admin-token}
    REDIS_URL: redis://redis:6379/0
  restart: unless-stopped
  depends_on:
    postgres: {condition: service_healthy}
  cpus: 1.0
  mem_limit: 512m

services:
  postgres:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: registration
    ports: ["127.0.0.1:5433:5432"]
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./db/schema.sql:/docker-entrypoint-initdb.d/01-schema.sql:ro
      - ./db/seed.sql:/docker-entrypoint-initdb.d/02-seed.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U postgres -d registration"]
      interval: 3s
      timeout: 3s
      retries: 20
    cpus: 2.0
    mem_limit: 1g
    networks:
      data: {ipv4_address: 172.20.2.10}

  api1:
    <<: *api
    environment: {<<: *api-env, INSTANCE: api1}
    networks:
      app: {ipv4_address: 172.20.1.11}
      data: {ipv4_address: 172.20.2.11}
  api2:
    <<: *api
    environment: {<<: *api-env, INSTANCE: api2}
    networks:
      app: {ipv4_address: 172.20.1.12}
      data: {ipv4_address: 172.20.2.12}

  worker:
    build: {context: ., dockerfile: app/Dockerfile}
    command: ["python", "-m", "app.queue_worker"]
    environment:
      DATABASE_URL: postgresql://app_rw:app_rw_pw@postgres:5432/registration
      REDIS_URL: redis://redis:6379/0
      WORKER_CONCURRENCY: "4"
    depends_on:
      postgres: {condition: service_healthy}
      redis: {condition: service_started}
    restart: unless-stopped
    cpus: 1.0
    mem_limit: 512m
    networks:
      app: {ipv4_address: 172.20.1.15}
      data: {ipv4_address: 172.20.2.13}

  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
    restart: unless-stopped
    volumes: ["redisdata:/data"]
    networks:
      app: {ipv4_address: 172.20.1.13}

  nginx:
    image: nginx:1.27-alpine
    ports: ["127.0.0.1:8080:80"]
    volumes: ["./nginx/nginx.conf:/etc/nginx/nginx.conf:ro"]
    depends_on: [api1, api2]
    networks:
      edge: {ipv4_address: 172.20.0.10}
      app: {ipv4_address: 172.20.1.10}

  prometheus:
    image: prom/prometheus:v2.54.1
    volumes: ["./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro"]
    ports: ["127.0.0.1:9090:9090"]
    networks:
      app: {ipv4_address: 172.20.1.14}
      mon: {ipv4_address: 172.20.3.10}

  grafana:
    image: grafana/grafana:11.2.0
    environment:
      GF_AUTH_ANONYMOUS_ENABLED: "true"
      GF_AUTH_ANONYMOUS_ORG_ROLE: Viewer
    volumes:
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning:ro
      - ./monitoring/grafana/dashboards:/var/lib/grafana/dashboards:ro
    ports: ["127.0.0.1:3000:3000"]
    depends_on: [prometheus]
    networks:
      mon: {ipv4_address: 172.20.3.11}

volumes:
  pgdata:
  redisdata:

networks:
  edge: {ipam: {config: [{subnet: 172.20.0.0/24}]}}
  app: {ipam: {config: [{subnet: 172.20.1.0/24}]}}
  data: {ipam: {config: [{subnet: 172.20.2.0/24}]}}
  mon: {ipam: {config: [{subnet: 172.20.3.0/24}]}}

```

## nginx/nginx.conf

```nginx
worker_processes auto;
events { worker_connections 4096; }
http {
    access_log off;
    limit_req_zone $binary_remote_addr zone=reg:10m rate=200r/s;
    limit_req_status 429;
    upstream api {
        server api1:8000;
        server api2:8000;
        keepalive 64;
    }
    server {
        listen 80;
        add_header X-Upstream $upstream_addr always;
        location /metrics { return 404; }
        location /register {
            limit_req zone=reg burst=100 nodelay;
            proxy_pass http://api;
            proxy_http_version 1.1;
            proxy_set_header Connection "";
            proxy_set_header Host $host;
        }
        location / {
            proxy_pass http://api;
            proxy_http_version 1.1;
            proxy_set_header Connection "";
            proxy_set_header Host $host;
        }
    }
}

```

## db/schema.sql

```sql
CREATE TABLE students (
    id   integer PRIMARY KEY,
    code text NOT NULL UNIQUE
);

CREATE TABLE courses (
    id         integer PRIMARY KEY,
    code       text NOT NULL UNIQUE,
    capacity   integer NOT NULL CHECK (capacity >= 0),
    seats_left integer NOT NULL,
    CONSTRAINT seats_in_range CHECK (seats_left >= 0 AND seats_left <= capacity)
);

CREATE TABLE registrations (
    id         bigserial PRIMARY KEY,
    student_id integer NOT NULL REFERENCES students(id),
    course_id  integer NOT NULL REFERENCES courses(id),
    idem_key   text UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_student_course UNIQUE (student_id, course_id)
);

CREATE ROLE app_rw LOGIN PASSWORD 'app_rw_pw';
CREATE ROLE backup_ro LOGIN PASSWORD 'backup_ro_pw';

GRANT SELECT ON students, courses, registrations TO app_rw;
GRANT INSERT, DELETE ON registrations TO app_rw;
GRANT UPDATE ON courses TO app_rw;
GRANT USAGE ON SEQUENCE registrations_id_seq TO app_rw;
GRANT SELECT ON students, courses, registrations TO backup_ro;

```

## db/seed.sql

```sql
INSERT INTO students(id, code)
SELECT g, 'SV' || lpad(g::text, 5, '0') FROM generate_series(1, 3000) g;

INSERT INTO courses(id, code, capacity, seats_left) VALUES
    (1, 'HOT101', 100, 100),
    (2, 'LAST1', 1, 1);

```

## app/registration_repo.py

```python
"""Hai cơ chế ghi đăng ký: atomic (đúng) và naive (check-then-act, có race để đối chứng)."""
import asyncio
from dataclasses import dataclass
from enum import Enum

import asyncpg


class RegisterStatus(str, Enum):
    CREATED = "CREATED"
    DUPLICATE = "DUPLICATE"
    FULL = "FULL"
    NOT_FOUND = "NOT_FOUND"
    KEY_REUSED = "KEY_REUSED"


@dataclass(frozen=True)
class RegisterResult:
    status: RegisterStatus
    seats_left: int | None = None


class _Full(Exception):
    """Dùng để rollback transaction khi hết chỗ."""


INSERT_SQL = (
    "INSERT INTO registrations(student_id, course_id, idem_key) "
    "VALUES ($1, $2, $3) ON CONFLICT DO NOTHING RETURNING id"
)


async def _classify_conflict(conn, student_id: int, course_id: int) -> RegisterResult:
    """INSERT bị bỏ qua: trùng (student, course) -> DUPLICATE; ngược lại key đã dùng cho yêu cầu khác."""
    seats = await conn.fetchval("SELECT seats_left FROM courses WHERE id=$1", course_id)
    exists = await conn.fetchval(
        "SELECT 1 FROM registrations WHERE student_id=$1 AND course_id=$2", student_id, course_id
    )
    if exists:
        return RegisterResult(RegisterStatus.DUPLICATE, seats)
    return RegisterResult(RegisterStatus.KEY_REUSED, seats)


async def register_atomic(pool, student_id: int, course_id: int, idem_key: str | None) -> RegisterResult:
    """INSERT (UNIQUE chặn trùng) + UPDATE ... WHERE seats_left > 0 trong 1 transaction."""
    async with pool.acquire() as conn:
        try:
            async with conn.transaction():
                row = await conn.fetchrow(INSERT_SQL, student_id, course_id, idem_key)
                if row is None:
                    return await _classify_conflict(conn, student_id, course_id)
                seats = await conn.fetchval(
                    "UPDATE courses SET seats_left = seats_left - 1 "
                    "WHERE id=$1 AND seats_left > 0 RETURNING seats_left",
                    course_id,
                )
                if seats is None:
                    raise _Full
                return RegisterResult(RegisterStatus.CREATED, seats)
        except _Full:
            return RegisterResult(RegisterStatus.FULL, 0)
        except asyncpg.ForeignKeyViolationError:
            return RegisterResult(RegisterStatus.NOT_FOUND)


async def register_naive(
    pool, student_id: int, course_id: int, idem_key: str | None, delay_ms: int = 10
) -> RegisterResult:
    """Đối chứng: đọc seats_left, kiểm tra, ghi sau — hai request cùng đọc thấy còn chỗ."""
    async with pool.acquire() as conn:
        seen = await conn.fetchval("SELECT seats_left FROM courses WHERE id=$1", course_id)
    if seen is None:
        return RegisterResult(RegisterStatus.NOT_FOUND)
    if seen <= 0:
        return RegisterResult(RegisterStatus.FULL, 0)
    await asyncio.sleep(delay_ms / 1000)
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(INSERT_SQL, student_id, course_id, idem_key)
        except asyncpg.ForeignKeyViolationError:
            return RegisterResult(RegisterStatus.NOT_FOUND)
        if row is None:
            return await _classify_conflict(conn, student_id, course_id)
        await conn.execute("UPDATE courses SET seats_left=$2 WHERE id=$1", course_id, seen - 1)
    return RegisterResult(RegisterStatus.CREATED, seen - 1)


async def get_course(pool, course_id: int) -> dict | None:
    row = await pool.fetchrow(
        "SELECT c.id, c.code, c.capacity, c.seats_left, "
        "(SELECT count(*) FROM registrations r WHERE r.course_id = c.id) AS registered "
        "FROM courses c WHERE c.id=$1",
        course_id,
    )
    return dict(row) if row else None


async def reset_course(pool, course_id: int, capacity: int) -> None:
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("DELETE FROM registrations WHERE course_id=$1", course_id)
            await conn.execute(
                "UPDATE courses SET capacity=$2, seats_left=$2 WHERE id=$1", course_id, capacity
            )

```

## tests/run_load.sh

```bash
#!/usr/bin/env bash
# Chạy k6 một mức tải. Dùng: ./tests/run_load.sh <vu> [duration]   (vu: 100 | 500 | 1000)
set -euo pipefail
cd "$(dirname "$0")/.."
VU="${1:?usage: run_load.sh <vu> [duration]}"
DURATION="${2:-60s}"
MODE="${MODE:-atomic}"
TAG=$([ "$MODE" = queue ] && echo kq || echo k6)
TS=$(date +%Y%m%dT%H%M%S)
PREFIX="results/${TAG}-${VU}vu-${TS}"
TOKEN="${ADMIN_TOKEN:-lab-admin-token}"

# Tiền điều kiện: nginx phải chia tải tới cả api1 và api2 (nginx giữ IP cũ nếu api bị tạo lại -> docker compose restart nginx)
SEEN=$(for _ in $(seq 1 30); do curl -fsS localhost:8080/health; echo; done | grep -o '"instance":"api[12]"' | sort -u | wc -l | tr -d ' ')
if [ "$SEEN" != "2" ]; then echo "ABORT: nginx chỉ chia tải tới $SEEN instance. Chạy: docker compose restart nginx" >&2; exit 1; fi

docker compose exec -T redis redis-cli DEL reg:queue >/dev/null
curl -fsS -X POST -H "X-Admin-Token: $TOKEN" "localhost:8080/admin/reset?course_id=1&capacity=100" >/dev/null

STATS="results/docker-stats-${VU}vu-${TS}.csv"
echo "timestamp_iso,container,cpu_percent,mem_usage" > "$STATS"
( while true; do
    docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}}' | sed "s/^/$(date -u +%FT%TZ),/" >> "$STATS"
    sleep 2
  done ) &
STATS_PID=$!
trap 'kill $STATS_PID 2>/dev/null || true' EXIT

docker run --rm --network dkhp_edge \
  -v "$PWD/results:/results" -v "$PWD/tests/k6:/scripts:ro" \
  -e VU="$VU" -e MODE="$MODE" -e DURATION="$DURATION" -e OUT_PREFIX="/${PREFIX}-summary" \
  grafana/k6:0.54.0 run --quiet --out "csv=/${PREFIX}.csv" /scripts/load.js | tee "${PREFIX}.log"

kill $STATS_PID 2>/dev/null || true
if [ "$MODE" = queue ]; then
  T0=$(date +%s); while [ "$(docker compose exec -T redis redis-cli LLEN reg:queue | tr -d '\r')" != "0" ]; do sleep 0.5; done
  sleep 1; echo "$(date -u +%FT%TZ) queue drained ${TAG}-${VU}vu-${TS}: $(( $(date +%s) - T0 )) s after load end" | tee "${PREFIX}-drain.txt"
fi
.venv/bin/python tests/consistency_check.py --label "${TAG}-${VU}vu-${TS}"

```

## Bảng tài nguyên, IP và quyền


Toàn bộ chạy bằng Docker Compose trên một máy (project `dkhp`). IP cố định khai báo trong `docker-compose.yml` (`ipv4_address`). Gateway của mỗi mạng là địa chỉ `.1`.

## Mạng

| Mạng | CIDR | Mục đích | Ra ngoài host |
|---|---|---|---|
| edge | 172.20.0.0/24 | Điểm vào: nginx, k6 | nginx qua 127.0.0.1:8080 |
| app | 172.20.1.0/24 | nginx, api, worker, redis, prometheus | không |
| data | 172.20.2.0/24 | api, worker và PostgreSQL | postgres qua 127.0.0.1:5433 (chỉ quản trị/kiểm thử) |
| mon | 172.20.3.0/24 | prometheus, grafana | grafana 127.0.0.1:3000, prometheus 127.0.0.1:9090 |

## Thành phần

| Thành phần | Mạng và IP | Cổng | CPU / RAM | Vai trò |
|---|---|---|---|---|
| nginx 1.27 | edge .10, app .10 | 80 (host 8080) | không giới hạn | Reverse proxy, chia tải round-robin, `limit_req` 200 r/s burst 100 cho `/register`, chặn `/metrics` |
| api1 | app .11, data .11 | 8000 | 1 CPU / 512 MB | FastAPI, 1 worker, pool 5–20 kết nối |
| api2 | app .12, data .12 | 8000 | 1 CPU / 512 MB | Bản sao của api1 |
| postgres 16 | data .10 | 5432 (host 5433) | 2 CPU / 1 GB | CSDL chính, volume `pgdata` |
| worker | app .15, data .13 | không mở cổng | 1 CPU / 512 MB | Tiêu thụ hàng đợi Redis (`mode=queue`), 4 consumer, ghi bằng `register_atomic` |
| redis 7 | app .13 | 6379 | mặc định | Hàng đợi cho phần mở rộng; `appendonly yes`, volume `redisdata` |
| prometheus | app .14, mon .10 | 9090 | mặc định | Thu `/metrics` của api1, api2 mỗi 5 s |
| grafana | mon .11 | 3000 | mặc định | Dashboard (xem ẩn danh, quyền Viewer) |

## Quyền

| Chủ thể | Được phép | Không được phép |
|---|---|---|
| Sinh viên (qua nginx :8080) | `POST /register` (`mode=atomic`; `naive` chỉ bật cho demo; `queue` cho phần mở rộng), `GET /courses/{id}`, `GET /tickets/{id}`, `GET /health` | `/metrics` (404), `/admin/*` nếu thiếu `X-Admin-Token` (401) |
| Quản trị (có `X-Admin-Token`) | `POST /admin/reset` | — |
| Role DB `app_rw` (dùng bởi api) | SELECT mọi bảng; INSERT, DELETE trên `registrations`; UPDATE `courses` | DDL, ghi `students`, tạo role |
| Role DB `backup_ro` (dành cho sao lưu chỉ đọc; hiện chỉ dùng để kiểm thử quyền trong `tests/test_schema.py`, script backup dùng `postgres`) | SELECT mọi bảng | INSERT, UPDATE, DELETE |
| Role `postgres` (superuser) | Khởi tạo schema, sao lưu/khôi phục, kiểm tra nhất quán | Không dùng trong api |
| Mạng edge | Chỉ thấy nginx | Không thấy postgres (postgres chỉ ở mạng data) |

Ghi chú bảo mật (môi trường lab, dữ liệu giả): mật khẩu role và token admin mặc định nằm trong repo; cổng host đều bind 127.0.0.1; không có xác thực người dùng cuối vì ngoài phạm vi đề (xem `docs/nhat-ky-loi.md`).

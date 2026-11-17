Đề tài 08. Thiết kế hệ thống đăng ký học phần trực tuyến
Xây dựng phương án hạ tầng CNTT cho hệ thống đăng ký môn học của một
trường đại học với 3.000 sinh viên. Phân tích hoạt động của máy chủ, tiến trình xử
lý yêu cầu, kết nối mạng và lưu trữ dữ liệu. Đề xuất giải pháp hạn chế quá tải khi
nhiều sinh viên đăng ký cùng thời điểm.

Hồ sơ nộp chung cho mọi đề
• Báo cáo 12–18 trang nội dung chính, gồm yêu cầu, giả định, kiến trúc, triển khai, kiểm thử, đánh giá và tài liệu tham khảo; phụ lục cấu hình không tính vào giới hạn trang.
• Sơ đồ hệ thống, bảng tài nguyên/IP/quyền phù hợp đề tài; file .pkt, cấu hình, script hoặc mã nguồn cần thiết; README ghi phiên bản, cách dựng lại và cách chạy kiểm thử.
• Bảng kiểm thử ghi đầu vào, thao tác, kết quả mong đợi, thực tế, đạt/chưa đạt và bằng chứng có dấu thời gian. Nộp dữ liệu đo gốc nếu đề có đánh giá hiệu năng.
• Video demo 5–7 phút; phiếu đóng góp cá nhân ghi nhiệm vụ, file tạo ra, bằng chứng và lỗi đã xử lý. Mỗi thành viên phải có sản phẩm kỹ thuật riêng.
Quy tắc triển khai
Chỉ sử dụng dữ liệu giả và môi trường được phép. Không bắt buộc mua thiết bị, thuê Cloud hay triển khai ứng dụng nghiệp vụ hoàn chỉnh. Nêu nguồn mã/cấu hình tham khảo và cách sử dụng AI; sinh viên chịu trách nhiệm giải thích, chỉnh sửa và chạy lại phần đã nộp
Packet Tracer chứng minh cấu hình và kết nối trong mô hình; không dùng kết quả đó để khẳng định thông lượng thực tế, độ phủ Wi-Fi hoặc khả năng chịu tải hệ thống thật.


Tiến độ và đánh giá
Các mốc thực hiện
Rubric đề xuất cần giảng viên chốt
Tỷ lệ bên dưới áp dụng bên trong điểm bài thi, khác với tỷ trọng cuối kỳ 50% của học phần. Chưa coi rubric là quy định đã phê duyệt.
Tiêu chí	Điểm tối đa
Nhóm — yêu cầu, giả định và lựa chọn giải pháp	10
Nhóm — thiết kế kiến trúc và tính toán có căn cứ	10
Nhóm — mô hình triển khai, giải thích các thông số	10
Nhóm — kiểm thử, số liệu và đánh giá giới hạn	10
Nhóm — báo cáo, cấu hình và hồ sơ minh chứng	10
Cá nhân — hoàn thành phần kỹ thuật có bằng chứng	15
Cá nhân — giải thích và thao tác trực tiếp	15
Cá nhân — vấn đáp về kiến trúc và tình huống thay đổi	20
Điểm bài thi thang 10 = (điểm nhóm + điểm cá nhân) / 10. Phần đóng góp vào điểm học phần = điểm bài thi × 0,5. Chỉ thực hiện quy đổi này khi rubric trên được giảng viên chốt.

Bảo vệ và phân công
Mỗi sinh viên trình bày phần việc, mở minh chứng và thực hiện một thao tác hoặc xử lý một thay đổi nhỏ. Giảng viên có thể hỏi cả kiến trúc chung. Câu hỏi trên phiếu là câu hỏi chuẩn bị, không phải toàn bộ câu hỏi bảo vệ.
Các vai trò SV1–SV4 là khung phân công; nhóm điền họ tên và mã sinh viên vào README. 
Mọi thành viên cùng tham gia kiểm thử, không giao ai chỉ làm slide hoặc báo cáo.
Lịch bảo vệ thông báo riêng. Mức nâng cao trên từng phiếu là lựa chọn sau khi hoàn thành yêu cầu bắt buộc, không thay thế minh chứng lõi và không tự động được cộng điểm.
Bài tập của nhóm sẽ nộp lên file driver mà giảng viên cung cấp.


Phiếu giao đề 08
Thiết kế hệ thống đăng ký học phần trực tuyến
Lớp: ..................  Nhóm: ..................  Hạn nộp: ..................
1 Bài toán và phạm vi
Hệ thống đăng ký học phần cho 3.000 sinh viên; tập trung xử lý đợt đăng ký đầu giờ.
2 Yêu cầu bắt buộc
1. Thiết kế luồng đăng ký, tiến trình xử lý, cơ sở dữ liệu và các điểm có thể nghẽn; tính ít nhất 2 kịch bản đồng thời.
2. Dựng dịch vụ đăng ký mẫu cho một học phần có số chỗ giới hạn; có thể dùng mã nguồn mẫu và phải giải thích được.
3. Cho nhiều yêu cầu tranh chỗ cuối; áp dụng cơ chế ghi nhất quán và ngăn đăng ký trùng; phân biệt với việc chỉ tăng CPU.
4. Đo 3 mức tải; đề xuất xếp hàng hoặc chia khung giờ, sao lưu và giám sát; nêu giới hạn suy rộng tới 3.000 sinh viên.
3 Kiểm thử nghiệm thu tối thiểu
KT1. Đăng ký hợp lệ làm giảm đúng một chỗ.
KT2. Gửi đồng thời nhiều yêu cầu cho chỗ cuối: không vượt chỉ tiêu.
KT3. Gửi lại cùng yêu cầu hoặc cùng sinh viên: không tạo đăng ký trùng.
4 Phân công và minh chứng cá nhân
SV1: Thiết kế kiến trúc và giả định tải. Nộp file hoặc số liệu kèm giải thích phần thực hiện.
SV2: Triển khai dịch vụ đăng ký mẫu. Nộp file hoặc số liệu kèm giải thích phần thực hiện.
SV3: Cấu hình lưu trữ và kiểm soát ghi. Nộp file hoặc số liệu kèm giải thích phần thực hiện.
SV4: Tạo tải, kiểm tra nhất quán và báo cáo. Nộp file hoặc số liệu kèm giải thích phần thực hiện.
5 Sản phẩm và bảo vệ
Nộp hồ sơ chung ở đầu tài liệu, kèm toàn bộ cấu hình/mô hình và bằng chứng KT1–KT3 của phiếu này. Nhóm 5 người áp dụng phần việc SV5 trong hướng dẫn chung.
Câu hỏi chuẩn bị: Vì sao hai yêu cầu cùng đọc thấy còn một chỗ có thể gây lỗi?
Mở rộng tự chọn: triển khai và kiểm thử một phương án thay thế cho một thành phần của đề; so sánh bằng cùng tiêu chí và số liệu.
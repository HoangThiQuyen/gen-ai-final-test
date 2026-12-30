# Quy trình sao lưu dữ liệu

Mã tài liệu: IT-BAK-005

Phiên bản: 1

Ngày hiệu lực: 01/01/2025

Phòng ban phụ trách: Công nghệ thông tin (IT)

Phạm vi: Nội bộ phòng Công nghệ thông tin

## 1. Mục đích và phạm vi

### 1.1. Mục đích

Quy trình này quy định cách phòng IT của Công ty Cổ phần Phần mềm Sao Mai sao lưu, lưu giữ, kiểm tra và khôi phục dữ liệu, nhằm bảo vệ dữ liệu của công ty và của khách hàng SaoMai POS trước các rủi ro như lỗi phần cứng, xoá nhầm, mã độc tống tiền hoặc sự cố phần mềm.

### 1.2. Phạm vi áp dụng

- Cơ sở dữ liệu sản xuất của dịch vụ SaoMai POS.
- Tệp cấu hình hệ thống và hạ tầng.
- Kho mã nguồn và hệ thống quản lý dự án.
- Kho tài liệu nội bộ, email công ty và hệ thống chấm công.
- Dữ liệu trên máy cá nhân của nhân viên không thuộc phạm vi sao lưu tự động. Nhân viên phải lưu tài liệu công việc trên kho nội bộ.

### 1.3. Định nghĩa

- **Sao lưu (backup)**: bản sao dữ liệu tại một thời điểm, dùng để khôi phục khi cần.
- **Bản sao lưu đầy đủ**: bản chứa toàn bộ dữ liệu cần sao lưu.
- **Bản sao lưu tăng dần**: chỉ chứa phần thay đổi từ bản trước.
- **Thời gian lưu giữ**: số bản sao lưu được giữ trước khi bị ghi đè hoặc xoá.
- **Thử khôi phục**: kiểm tra bản sao lưu bằng cách khôi phục thật lên môi trường thử nghiệm.

## 2. Lịch sao lưu và thời gian lưu giữ

### 2.1. Thông số chính

| Hạng mục | Quy định |
| --- | --- |
| Tần suất | Hằng ngày |
| Giờ chạy | 01:00 mỗi ngày |
| Số bản lưu giữ | 30 bản gần nhất |
| Thử khôi phục | Mỗi quý |

Tóm tắt: **sao lưu hằng ngày lúc 01:00; giữ 30 bản; thử khôi phục mỗi quý.**

### 2.2. Giải thích

Công việc sao lưu tự động chạy lúc 01:00, là khung giờ ít người dùng nhất của hệ thống. Mỗi ngày tạo một bản sao lưu. IT giữ 30 bản gần nhất, tức khoảng 30 ngày dữ liệu, bản cũ nhất sẽ bị xoá khi có bản mới vượt quá số lượng này. Mỗi quý IT phải thực hiện thử khôi phục ít nhất một lần để chứng minh bản sao lưu dùng được.

### 2.3. Kiểu sao lưu

- Chủ nhật hằng tuần: sao lưu đầy đủ.
- Các ngày còn lại: sao lưu tăng dần dựa trên bản đầy đủ gần nhất.
- Mỗi bản sao lưu, dù đầy đủ hay tăng dần, được tính là một bản trong số 30 bản lưu giữ.

### 2.4. Nơi lưu trữ

1. Bản chính lưu trên hệ thống lưu trữ riêng trong trung tâm dữ liệu chính.
2. Bản thứ hai được sao chép tự động sang địa điểm khác ở văn phòng Hà Nội để phòng trường hợp mất toàn bộ địa điểm chính. Chi tiết xem IT-DRP-007.
3. Mọi bản sao lưu đều được mã hoá khi lưu và khi truyền.

## 3. Quy trình thực hiện hằng ngày

1. **01:00**: hệ thống tự động khởi chạy công việc sao lưu.
2. **Kiểm tra**: sau khi hoàn tất, hệ thống kiểm tra tổng kiểm (checksum) của bản sao lưu.
3. **Ghi nhận**: kết quả thành công hoặc thất bại ghi vào nhật ký và gửi báo cáo ngắn đến hộp thư nhóm it-ops@saomai.vn.
4. **Xử lý lỗi**: kỹ sư IT trực theo dõi, nếu thất bại phải chạy lại trong buổi sáng cùng ngày và ghi phiếu sự cố theo IT-INC-003.
5. **Dọn dẹp**: hệ thống xoá bản quá hạn, bảo đảm chỉ giữ 30 bản.

Kỹ sư IT được phân công kiểm tra báo cáo sao lưu mỗi ngày làm việc trước 09:00. Báo cáo bỏ sót hoặc thất bại hai ngày liên tiếp được báo ngay cho trưởng phòng IT.

## 4. Thử khôi phục định kỳ

### 4.1. Tần suất

Mỗi quý, IT thực hiện thử khôi phục: vào tháng 3, tháng 6, tháng 9 và tháng 12.

### 4.2. Các bước

1. Chọn ngẫu nhiên một bản sao lưu trong các bản đang lưu giữ, ưu tiên bản của cơ sở dữ liệu SaoMai POS.
2. Khôi phục lên môi trường thử nghiệm tách biệt khỏi môi trường sản xuất.
3. Kiểm tra tính toàn vẹn: số bản ghi, truy vấn mẫu, khả năng khởi động ứng dụng.
4. Đo thời gian khôi phục và so với mục tiêu trong kế hoạch IT-DRP-007.
5. Lập biên bản gồm ngày thực hiện, bản được chọn, kết quả, vấn đề phát hiện và hành động khắc phục.
6. Trưởng phòng IT ký duyệt biên bản và lưu hồ sơ ít nhất 3 năm.

### 4.3. Khi thử khôi phục thất bại

Nếu không khôi phục được hoặc dữ liệu hỏng, IT xếp vấn đề ở mức P2 theo IT-INC-003, tìm nguyên nhân, sửa cấu hình và thử lại trong vòng 5 ngày làm việc.

## 5. Yêu cầu khôi phục dữ liệu

### 5.1. Khi nào cần khôi phục

Ví dụ nhân viên xoá nhầm tệp trên kho nội bộ, cơ sở dữ liệu bị hỏng, hoặc cần khôi phục một khách hàng theo yêu cầu hợp lệ.

### 5.2. Quy trình

1. Người cần khôi phục tạo yêu cầu trên cổng hỗ trợ IT, nêu rõ dữ liệu, vị trí, thời điểm muốn khôi phục.
2. Quản lý trực tiếp phê duyệt. Dữ liệu hạn chế cần thêm phê duyệt của trưởng phòng sở hữu.
3. IT khôi phục vào vị trí tạm để người yêu cầu kiểm tra, không ghi đè lên dữ liệu hiện hành nếu chưa được xác nhận.
4. Người yêu cầu xác nhận, IT đóng yêu cầu.

Vì chỉ giữ 30 bản, dữ liệu bị xoá quá lâu so với phạm vi này có thể không khôi phục được. Nhân viên cần báo sớm.

## 6. Bảo mật và kiểm soát

- Chỉ nhân sự IT được ủy quyền mới được truy cập hệ thống sao lưu và khoá mã hoá.
- Khoá mã hoá được lưu tách biệt khỏi dữ liệu sao lưu, có bản dự phòng do trưởng phòng IT giữ.
- Mọi thao tác khôi phục và xoá bản sao lưu đều được ghi nhật ký.
- Ít nhất một bản sao lưu được lưu ở chế độ không thể sửa đổi để chống mã độc tống tiền.
- Khi xoá dữ liệu theo yêu cầu pháp lý, bản sao lưu liên quan sẽ hết hạn tự nhiên theo vòng 30 bản.

## 7. Trách nhiệm

- **Kỹ sư IT vận hành**: giám sát sao lưu hằng ngày, xử lý lỗi, thực hiện thử khôi phục.
- **Trưởng phòng IT**: duyệt biên bản, bảo đảm nguồn lực và ngân sách lưu trữ.
- **Chủ sở hữu dữ liệu**: xác định dữ liệu quan trọng cần sao lưu và thời gian cần giữ.
- **Nhân viên**: lưu tài liệu công việc trên kho nội bộ, không chỉ lưu trên máy cá nhân.

## 8. Ví dụ minh hoạ

**Ví dụ 1.** Chị Bùi Thanh Vân vô tình xoá thư mục hợp đồng vào chiều thứ Tư. Chị tạo yêu cầu khôi phục, IT chọn bản sao lưu 01:00 sáng cùng ngày, khôi phục vào thư mục tạm để chị kiểm tra.

**Ví dụ 2.** Vào cuối quý ba, anh Cao Đình Nam là kỹ sư IT chọn bản sao lưu cơ sở dữ liệu của ngày 12 tháng 9, khôi phục lên môi trường thử, kiểm tra thành công và lập biên bản quý.

## 9. Câu hỏi thường gặp

**Hỏi: Hệ thống sao lưu chạy lúc mấy giờ?**
Đáp: Hằng ngày lúc 01:00.

**Hỏi: Công ty giữ bao nhiêu bản sao lưu?**
Đáp: 30 bản gần nhất.

**Hỏi: Bao lâu thử khôi phục một lần?**
Đáp: Mỗi quý.

**Hỏi: Tôi xoá nhầm file từ 2 tháng trước, có lấy lại được không?**
Đáp: Nhiều khả năng không, vì chỉ giữ 30 bản. Hãy báo IT sớm để được hỗ trợ.

**Hỏi: Dữ liệu trên laptop cá nhân có được sao lưu không?**
Đáp: Không tự động. Hãy lưu tài liệu trên kho nội bộ.

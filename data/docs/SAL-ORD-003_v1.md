# Quy trình xử lý đơn hàng và triển khai

Mã tài liệu: SAL-ORD-003
Phiên bản: 1
Ngày hiệu lực: 01/03/2025
Phòng ban phụ trách: Kinh doanh (Sales)
Phạm vi: Nội bộ phòng Kinh doanh

## 1. Mục đích

Quy trình này mô tả các bước xử lý một đơn hàng SaoMai POS, từ lúc khách hàng đồng ý mua cho đến khi hệ thống được triển khai xong và bàn giao. Mục tiêu là mọi khách hàng đều nhận được dịch vụ đúng cam kết, đúng thời hạn, và các bộ phận phối hợp (Kinh doanh, Kế toán, Triển khai, Hỗ trợ kỹ thuật) hiểu rõ phần việc của mình.

## 2. Phạm vi áp dụng

- Áp dụng cho mọi đơn hàng mới và đơn gia hạn của khách hàng trực tiếp, thuộc gói Basic, Pro hoặc Enterprise.
- Áp dụng cho nhân viên kinh doanh ở trụ sở Quận 3 TP.HCM và văn phòng Cầu Giấy Hà Nội.
- Không bao gồm quy trình xử lý sự cố sau triển khai, vốn thuộc phạm vi của đội hỗ trợ kỹ thuật.

## 3. Định nghĩa

- **Đơn hàng**: yêu cầu mua dịch vụ đã có báo giá được khách hàng chấp nhận và hợp đồng đã ký.
- **Ngày nhận thanh toán**: ngày tiền của khách hàng được kế toán xác nhận đã về tài khoản của Sao Mai.
- **Triển khai**: toàn bộ công việc cấu hình tài khoản, cài đặt phần mềm tại các cửa hàng, nhập dữ liệu ban đầu, đào tạo và bàn giao.
- **Ngày làm việc**: các ngày từ thứ Hai đến thứ Sáu, không tính ngày nghỉ lễ theo lịch công ty.
- **Biên bản bàn giao**: văn bản xác nhận hai bên đã hoàn tất triển khai, có chữ ký của đại diện khách hàng.

## 4. Quy trình tổng thể

### 4.1. Bước 1: Tiếp nhận và kiểm tra hợp đồng

Nhân viên kinh doanh nộp hợp đồng đã ký và báo giá liên quan lên hệ thống nội bộ. Quản lý phòng Kinh doanh kiểm tra bốn điểm: tên pháp nhân khách hàng, gói dịch vụ, số cửa hàng và chiết khấu đã áp dụng (nếu có). Hợp đồng thiếu thông tin sẽ được trả lại để bổ sung trong vòng 1 ngày làm việc.

### 4.2. Bước 2: Xuất hoá đơn và thu tiền

Kế toán doanh thu xuất yêu cầu thanh toán dựa trên hợp đồng. Khách hàng chuyển khoản theo thông tin ghi trên hợp đồng. Kế toán xác nhận khi tiền về và gửi thông báo cho nhân viên kinh doanh cùng đội triển khai. Đây là ngày nhận thanh toán, dùng làm mốc tính thời hạn triển khai.

### 4.3. Bước 3: Mở phiếu triển khai

Ngay khi nhận thông báo thanh toán, nhân viên kinh doanh mở phiếu triển khai và đính kèm các thông tin:

- Danh sách cửa hàng, địa chỉ và số quầy thu ngân.
- Người liên hệ kỹ thuật phía khách hàng.
- Yêu cầu đặc biệt như nhập danh mục hàng hoá hoặc kết nối máy in, máy quét mã vạch.
- Gói dịch vụ và các tính năng đã được cam kết.

### 4.4. Bước 4: Triển khai

Đội triển khai nhận phiếu, liên hệ khách hàng trong vòng 1 ngày làm việc để chốt lịch, rồi thực hiện cấu hình và cài đặt. Cam kết triển khai: **hoàn tất triển khai trong 5 ngày làm việc sau khi nhận thanh toán**. Thời hạn này được tính từ ngày làm việc đầu tiên sau ngày nhận thanh toán đến khi gửi biên bản bàn giao.

### 4.5. Bước 5: Đào tạo và bàn giao

Đội triển khai hướng dẫn nhân viên thu ngân và quản lý cửa hàng sử dụng phần mềm. Sau đó hai bên ký biên bản bàn giao. Nhân viên kinh doanh lưu biên bản vào CRM và chuyển cơ hội sang trạng thái hoàn tất.

### 4.6. Bước 6: Theo dõi sau triển khai

Nhân viên kinh doanh gọi điện hoặc nhắn tin thăm hỏi khách hàng sau 7 ngày kể từ ngày bàn giao để ghi nhận mức hài lòng và phát hiện sớm khó khăn khi sử dụng. Các vấn đề kỹ thuật được chuyển cho đội hỗ trợ.

## 5. Bảng tóm tắt thời hạn

| Bước | Người chịu trách nhiệm | Thời hạn |
| --- | --- | --- |
| Kiểm tra hợp đồng | Quản lý phòng Kinh doanh | 1 ngày làm việc |
| Xác nhận thanh toán | Kế toán doanh thu | Trong ngày tiền về |
| Mở phiếu triển khai | Nhân viên kinh doanh | Trong ngày nhận thông báo |
| Triển khai và bàn giao | Đội triển khai | 5 ngày làm việc sau khi nhận thanh toán |
| Thăm hỏi sau bàn giao | Nhân viên kinh doanh | 7 ngày sau bàn giao |

## 6. Trường hợp đặc biệt

### 6.1. Khách hàng chậm cung cấp thông tin

Nếu khách hàng chưa cung cấp đủ thông tin cần thiết (danh mục hàng hoá, thông tin cửa hàng), đội triển khai ghi nhận ngày bắt đầu chờ. Thời gian chờ không được tính vào thời hạn 5 ngày làm việc. Nhân viên kinh doanh có trách nhiệm đôn đốc khách hàng và cập nhật CRM.

### 6.2. Đơn hàng nhiều cửa hàng

Với khách hàng chuỗi có nhiều cửa hàng ở xa nhau, đội triển khai có thể chia thành nhiều đợt. Cửa hàng đầu tiên vẫn được hoàn tất theo thời hạn cam kết ở mục 4.4, các cửa hàng còn lại theo lịch hai bên thống nhất bằng văn bản.

### 6.3. Đơn gia hạn

Đơn gia hạn không cần triển khai lại. Sau khi nhận thanh toán, kế toán thông báo cho nhân viên kinh doanh, và đội hỗ trợ kỹ thuật gia hạn thời hạn sử dụng của tài khoản trong cùng ngày làm việc.

### 6.4. Hoàn tiền và huỷ đơn

Khách hàng muốn huỷ đơn trước khi triển khai bắt đầu phải gửi yêu cầu bằng văn bản cho nhân viên kinh doanh. Việc hoàn tiền được kế toán xử lý theo điều khoản hợp đồng. Nhân viên không tự cam kết hoàn tiền với khách hàng.

## 7. Trách nhiệm các bên

- **Nhân viên kinh doanh**: nộp hồ sơ đầy đủ, mở phiếu đúng hạn, là đầu mối liên lạc với khách hàng trong suốt quá trình.
- **Quản lý phòng Kinh doanh**: duyệt hợp đồng, xử lý các trường hợp ngoại lệ.
- **Kế toán doanh thu**: xuất yêu cầu thanh toán, xác nhận tiền về và thông báo kịp thời.
- **Đội triển khai**: thực hiện triển khai đúng hạn, lập biên bản bàn giao.
- **Đội hỗ trợ kỹ thuật**: tiếp nhận khách hàng sau bàn giao.

## 8. Câu hỏi thường gặp

**Thời hạn triển khai là bao lâu?**
Triển khai trong 5 ngày làm việc sau khi nhận thanh toán.

**Nếu khách hàng chưa trả tiền thì có triển khai trước không?**
Không. Phiếu triển khai chỉ được mở sau khi kế toán xác nhận đã nhận thanh toán. Trường hợp muốn triển khai trước, nhân viên phải xin ngoại lệ bằng văn bản từ quản lý phòng Kinh doanh.

**Ngày nghỉ lễ có được tính vào 5 ngày làm việc không?**
Không. Chỉ tính các ngày làm việc từ thứ Hai đến thứ Sáu, trừ ngày nghỉ lễ theo lịch công ty.

**Ai ký biên bản bàn giao?**
Đại diện có thẩm quyền của khách hàng và người phụ trách triển khai của Sao Mai.

**Nếu công ty trễ hạn triển khai thì sao?**
Nhân viên kinh doanh báo ngay cho quản lý phòng, thông báo lý do và ngày dự kiến mới cho khách hàng, đồng thời ghi nhận trong CRM để xem xét cải tiến.

## 9. Ví dụ minh hoạ

Công ty khách hàng A ký hợp đồng thứ Hai, chuyển khoản và được kế toán xác nhận vào thứ Tư. Phiếu triển khai được mở ngay trong thứ Tư. Mốc tính thời hạn bắt đầu từ thứ Năm. Đội triển khai cần hoàn tất và gửi biên bản bàn giao chậm nhất vào thứ Tư tuần kế tiếp, nếu trong khoảng đó không có ngày nghỉ lễ. Nhân viên kinh doanh sẽ gọi thăm hỏi khách hàng sau 7 ngày kể từ ngày bàn giao.

## 10. Liên hệ

Câu hỏi về quy trình gửi tới sales@saomai.vn. Câu hỏi kỹ thuật trong quá trình triển khai gửi tới đội triển khai qua phiếu trên hệ thống nội bộ.

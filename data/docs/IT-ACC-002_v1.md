# Quy trình cấp và thu hồi tài khoản

Mã tài liệu: IT-ACC-002

Phiên bản: 1

Ngày hiệu lực: 01/01/2025

Phòng ban phụ trách: Công nghệ thông tin (IT)

Phạm vi: Nội bộ phòng Công nghệ thông tin

## 1. Mục đích và phạm vi

### 1.1. Mục đích

Quy trình này quy định cách phòng IT của Công ty Cổ phần Phần mềm Sao Mai cấp, thay đổi và thu hồi tài khoản người dùng trên các hệ thống nội bộ. Mục tiêu là bảo đảm mỗi nhân viên có đủ quyền để làm việc nhưng không hơn mức cần thiết, và mọi quyền truy cập được chấm dứt kịp thời khi không còn nhu cầu.

### 1.2. Phạm vi áp dụng

- Áp dụng cho nhân viên chính thức, thử việc, thực tập sinh và cộng tác viên tại trụ sở Quận 3 TP.HCM và văn phòng Cầu Giấy, Hà Nội.
- Áp dụng cho các hệ thống: email công ty tên miền saomai.vn, kho tài liệu nội bộ, hệ thống chấm công, công cụ quản lý mã nguồn, hệ thống quản lý khách hàng, VPN và các môi trường vận hành SaoMai POS.

### 1.3. Định nghĩa

- **Tài khoản**: danh tính số của người dùng, gồm tên đăng nhập, mật khẩu và các quyền đi kèm.
- **Nguyên tắc đặc quyền tối thiểu**: người dùng chỉ được cấp quyền cần thiết cho công việc.
- **Phân quyền theo vai trò (RBAC)**: quyền gắn với vai trò công việc thay vì gán riêng lẻ cho từng người.
- **Thu hồi**: vô hiệu hoá hoặc xoá quyền truy cập của tài khoản.

## 2. Nguyên tắc chung

1. Mỗi người một tài khoản định danh, không dùng chung tài khoản.
2. Quyền được cấp theo vai trò và theo nguyên tắc đặc quyền tối thiểu.
3. Mọi yêu cầu cấp quyền phải có phê duyệt của quản lý trực tiếp và được lưu vết.
4. Quyền truy cập dữ liệu mật hoặc hạn chế cần thêm phê duyệt của trưởng phòng sở hữu dữ liệu.
5. Tài khoản quản trị (admin) được tách riêng khỏi tài khoản làm việc hằng ngày và chỉ cấp cho nhân sự IT được ủy quyền.
6. Bắt buộc bật xác thực hai lớp cho mọi tài khoản.

## 3. Quy trình cấp tài khoản

### 3.1. Thời hạn cấp

Tài khoản mới được **cấp trong 1 ngày làm việc** kể từ khi IT nhận được yêu cầu hợp lệ, gồm đủ thông tin và phê duyệt. Với nhân viên mới, HR nên gửi yêu cầu ít nhất 3 ngày làm việc trước ngày nhận việc để IT chuẩn bị thiết bị, nhưng thời hạn cấp tài khoản vẫn tính là 1 ngày làm việc sau khi yêu cầu hợp lệ.

### 3.2. Các bước thực hiện

1. **Gửi yêu cầu**: HR hoặc quản lý trực tiếp tạo yêu cầu "Cấp tài khoản mới" trên cổng hỗ trợ IT, ghi họ tên, phòng ban, chức danh, ngày bắt đầu, danh sách hệ thống cần truy cập.
2. **Phê duyệt**: quản lý trực tiếp phê duyệt. Quyền vào dữ liệu hạn chế cần thêm trưởng phòng liên quan.
3. **Tạo tài khoản**: IT tạo tài khoản email dạng `ten.phongban@saomai.vn`, ví dụ `lan.hr@saomai.vn`, gán nhóm quyền theo vai trò.
4. **Thiết lập bảo mật**: bật xác thực hai lớp, đặt mật khẩu tạm thời bắt buộc đổi ở lần đăng nhập đầu.
5. **Bàn giao**: IT gửi thông tin đăng nhập qua kênh an toàn, hướng dẫn nhân viên mới và yêu cầu ký xác nhận quy định an toàn thông tin.
6. **Ghi nhận**: IT cập nhật danh mục tài khoản và đóng yêu cầu.

### 3.3. Yêu cầu mật khẩu

- Tối thiểu 12 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt.
- Không dùng lại mật khẩu cũ và không dùng thông tin cá nhân dễ đoán.
- Không chia sẻ mật khẩu qua tin nhắn hoặc email.

## 4. Thay đổi quyền

Khi nhân viên chuyển phòng ban hoặc đổi vai trò, quản lý mới gửi yêu cầu thay đổi quyền. IT gỡ các quyền không còn phù hợp và cấp quyền mới trong 1 ngày làm việc. Quyền cũ phải được gỡ cùng lúc để tránh tích tụ quyền.

Các yêu cầu cấp quyền tạm thời, ví dụ cho dự án ngắn hạn, phải ghi rõ ngày hết hạn. Hệ thống tự động thu hồi khi quá hạn.

## 5. Quy trình thu hồi tài khoản

### 5.1. Nguyên tắc

Khi nhân viên nghỉ việc, tài khoản và mọi quyền truy cập phải được **thu hồi ngay trong ngày nghỉ việc**, cụ thể là vào cuối giờ làm việc cuối cùng của nhân viên hoặc theo thời điểm HR báo, tuỳ điều kiện nào đến trước.

### 5.2. Các bước thực hiện

1. **Thông báo**: HR gửi thông báo nghỉ việc cho IT ngay khi có quyết định, nêu rõ ngày làm việc cuối cùng, tối thiểu 3 ngày làm việc trước đó nếu có thể.
2. **Bàn giao dữ liệu**: nhân viên bàn giao tài liệu, mã nguồn và quyền sở hữu tệp cho quản lý trực tiếp.
3. **Vô hiệu hoá**: vào ngày nghỉ việc, IT vô hiệu hoá tài khoản email, VPN, công cụ mã nguồn, hệ thống khách hàng và các hệ thống khác. Phiên đăng nhập đang hoạt động bị ngắt.
4. **Thu hồi thiết bị**: HR và IT nhận lại máy tính, thẻ ra vào, khoá bảo mật và các thiết bị khác.
5. **Chuyển tiếp thư**: email của người nghỉ việc được chuyển cho quản lý trực tiếp trong thời gian cần thiết.
6. **Lưu trữ và xoá**: dữ liệu được lưu trữ theo quy định bảo quản, tài khoản bị xoá hoàn toàn sau thời gian lưu giữ do IT và HR thống nhất.

### 5.3. Trường hợp nghỉ việc đột xuất hoặc bị kỷ luật

Trong các tình huống chấm dứt hợp đồng đột xuất hoặc có rủi ro an ninh, HR báo IT ngay lập tức và IT vô hiệu hoá quyền truy cập ngay khi nhận được thông báo, kể cả ngoài giờ.

## 6. Rà soát định kỳ

- Mỗi quý, IT và các trưởng phòng rà soát danh sách tài khoản và quyền, loại bỏ quyền không còn cần thiết.
- Tài khoản không hoạt động quá 90 ngày được khoá và thông báo cho quản lý.
- Tài khoản quản trị được rà soát hằng tháng.
- Kết quả rà soát được lưu cùng biên bản để phục vụ kiểm toán.

## 7. Trách nhiệm

| Vai trò | Trách nhiệm chính |
| --- | --- |
| Nhân viên | Bảo mật thông tin đăng nhập, bàn giao dữ liệu khi nghỉ việc |
| Quản lý trực tiếp | Phê duyệt đúng nhu cầu, xác nhận bàn giao |
| HR | Thông báo nhân sự mới, chuyển bộ phận và nghỉ việc đúng hạn cho IT |
| IT | Cấp, sửa, thu hồi tài khoản đúng thời hạn và lưu vết |

## 8. Ví dụ minh hoạ

**Ví dụ 1.** Chị Ngô Khánh Linh sẽ vào làm tại phòng Kinh doanh vào thứ Hai. HR gửi yêu cầu vào thứ Tư tuần trước. IT hoàn tất tài khoản trong vòng 1 ngày làm việc, tức muộn nhất là thứ Năm, và chuẩn bị máy tính cho ngày nhận việc.

**Ví dụ 2.** Anh Đinh Văn Sơn nộp đơn nghỉ việc, ngày làm việc cuối là 30 của tháng. HR báo IT trước đó. Đến cuối ngày 30, IT vô hiệu hoá toàn bộ tài khoản của anh, đúng nguyên tắc thu hồi ngay trong ngày nghỉ việc.

**Ví dụ 3.** Anh Mai Quốc Thịnh chuyển từ nhóm Kỹ thuật sang phòng Kinh doanh. Quản lý mới gửi yêu cầu thay đổi, IT gỡ quyền vào công cụ mã nguồn và cấp quyền vào hệ thống khách hàng trong vòng 1 ngày làm việc.

## 9. Câu hỏi thường gặp

**Hỏi: Bao lâu thì tôi có tài khoản sau khi có yêu cầu hợp lệ?**
Đáp: Trong 1 ngày làm việc.

**Hỏi: Khi nào tài khoản của người nghỉ việc bị thu hồi?**
Đáp: Ngay trong ngày nghỉ việc.

**Hỏi: Tôi có được dùng chung tài khoản với đồng nghiệp không?**
Đáp: Không. Mỗi người một tài khoản.

**Hỏi: Muốn truy cập tạm thời cho dự án thì làm thế nào?**
Đáp: Gửi yêu cầu quyền tạm thời có ngày hết hạn, hệ thống tự thu hồi khi quá hạn.

**Hỏi: Quên mật khẩu thì sao?**
Đáp: Dùng chức năng đặt lại mật khẩu hoặc gửi yêu cầu tới it-support@saomai.vn. IT sẽ xác minh danh tính trước khi đặt lại.

# Hướng dẫn kết nối VPN

Mã tài liệu: IT-VPN-001

Phiên bản: 1

Ngày hiệu lực: 01/01/2025

Phòng ban phụ trách: Công nghệ thông tin (IT)

Phạm vi: Nội bộ phòng Công nghệ thông tin

## 1. Mục đích và phạm vi

### 1.1. Mục đích

Tài liệu này hướng dẫn nhân viên Công ty Cổ phần Phần mềm Sao Mai kết nối an toàn vào mạng nội bộ khi làm việc từ xa, công tác hoặc làm việc ngoài văn phòng, thông qua dịch vụ VPN do phòng IT quản lý. VPN mã hoá toàn bộ lưu lượng giữa thiết bị của bạn và hệ thống nội bộ, giúp bảo vệ mã nguồn SaoMai POS, dữ liệu khách hàng và các tài liệu nội bộ.

### 1.2. Phạm vi áp dụng

- Áp dụng cho mọi nhân viên có nhu cầu truy cập hệ thống nội bộ từ bên ngoài văn phòng Quận 3 TP.HCM và văn phòng Cầu Giấy, Hà Nội.
- Áp dụng cho máy tính do công ty cấp. Thiết bị cá nhân chỉ được dùng khi IT đã kiểm tra và phê duyệt.
- Đối tác bên ngoài muốn truy cập phải có người bảo lãnh là nhân viên Sao Mai và được IT cấp tài khoản tạm thời.

### 1.3. Định nghĩa

- **VPN (Virtual Private Network)**: mạng riêng ảo, tạo kênh kết nối mã hoá qua Internet.
- **WireGuard**: giao thức VPN hiện đại, nhẹ, nhanh, được Sao Mai chọn làm giao thức chính.
- **Peer**: một thiết bị đã được đăng ký với máy chủ VPN, có cặp khoá riêng.
- **Phiên (session)**: khoảng thời gian một kết nối VPN được duy trì liên tục.

## 2. Thông số kỹ thuật

### 2.1. Bảng thông số

| Thông số | Giá trị |
| --- | --- |
| Giao thức | WireGuard |
| Cổng kết nối | 51820 (UDP) |
| Thời gian phiên tối đa | 12 giờ |
| Máy chủ | vpn.saomai.vn |
| Xác thực | Khoá WireGuard kết hợp xác thực hai lớp |

Tóm tắt: Sao Mai **dùng WireGuard, cổng 51820, một phiên VPN tối đa 12 giờ**.

### 2.2. Ý nghĩa của giới hạn phiên

Sau 12 giờ kết nối liên tục, phiên sẽ tự động bị ngắt và bạn cần kết nối lại. Quy định này giảm rủi ro khi thiết bị bị mất hoặc bị chiếm quyền, vì khoá phiên không tồn tại vô thời hạn. Việc kết nối lại chỉ mất vài giây và không làm mất dữ liệu đã lưu trên hệ thống nội bộ, nhưng bạn nên lưu công việc đang làm trước khi hết phiên.

### 2.3. Yêu cầu về mạng

Mạng của bạn phải cho phép lưu lượng UDP đi ra qua cổng 51820. Một số mạng Wi-Fi công cộng, khách sạn hoặc sân bay chặn cổng này. Khi gặp tình huống đó, hãy dùng điểm phát sóng từ điện thoại hoặc liên hệ IT để được hướng dẫn.

## 3. Điều kiện trước khi sử dụng

1. Tài khoản nhân viên đang hoạt động và đã bật xác thực hai lớp.
2. Thiết bị cài hệ điều hành còn được hỗ trợ cập nhật bảo mật, đã bật mã hoá ổ đĩa và có phần mềm diệt mã độc do công ty cung cấp.
3. Đã gửi yêu cầu cấp quyền VPN qua cổng hỗ trợ IT và được quản lý trực tiếp phê duyệt.
4. Đã đọc và đồng ý quy định sử dụng VPN tại mục 6.

## 4. Hướng dẫn cài đặt và kết nối

### 4.1. Đăng ký quyền VPN

1. Truy cập cổng hỗ trợ IT nội bộ, chọn mục "Yêu cầu truy cập VPN".
2. Ghi rõ lý do sử dụng và thiết bị sẽ dùng.
3. Chờ quản lý trực tiếp phê duyệt. IT xử lý trong vòng 1 ngày làm việc sau khi có phê duyệt.
4. Nhận email hướng dẫn kèm tệp cấu hình có đuôi .conf hoặc mã QR.

### 4.2. Cài đặt trên máy tính Windows hoặc macOS

1. Tải ứng dụng WireGuard chính thức từ kho phần mềm nội bộ của công ty.
2. Mở ứng dụng, chọn "Thêm đường hầm" rồi nhập tệp cấu hình nhận từ IT.
3. Bấm "Kích hoạt" để kết nối.
4. Nhập mã xác thực hai lớp khi hệ thống yêu cầu.
5. Kiểm tra trạng thái: biểu tượng chuyển màu xanh và bạn có thể truy cập các trang nội bộ.

### 4.3. Cài đặt trên điện thoại

1. Cài ứng dụng WireGuard từ cửa hàng ứng dụng chính thức của hệ điều hành.
2. Chọn thêm đường hầm bằng cách quét mã QR do IT gửi.
3. Đặt tên đường hầm là "SaoMai-VPN" và kích hoạt.

### 4.4. Ngắt kết nối

Khi làm xong việc, hãy tắt đường hầm. Không để VPN chạy qua đêm khi không dùng. Phiên cũng sẽ tự ngắt khi đạt giới hạn 12 giờ.

## 5. Xử lý lỗi thường gặp

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
| --- | --- | --- |
| Không kết nối được | Mạng chặn cổng 51820 | Đổi sang mạng khác hoặc dùng 4G |
| Kết nối được nhưng không vào được trang nội bộ | Cấu hình DNS sai | Nhập lại tệp cấu hình mới nhất |
| Bị ngắt sau một thời gian dài | Hết giới hạn phiên 12 giờ | Kết nối lại bình thường |
| Báo lỗi xác thực | Mã hai lớp sai hoặc lệch giờ | Đồng bộ giờ thiết bị, thử lại |
| Tốc độ chậm | Mạng nhà yếu | Dùng cáp mạng hoặc đến gần bộ phát Wi-Fi |

Nếu đã thử các bước trên mà chưa được, gửi yêu cầu hỗ trợ đến it-support@saomai.vn kèm ảnh chụp lỗi và thời điểm xảy ra. Sự cố ảnh hưởng nhiều người được xử lý theo quy trình IT-INC-003.

## 6. Quy định sử dụng

- Không chia sẻ tệp cấu hình hoặc khoá riêng cho người khác, kể cả đồng nghiệp.
- Không dùng VPN của công ty để truy cập nội dung vi phạm pháp luật hoặc ngoài mục đích công việc.
- Không cài VPN khác chạy song song với đường hầm công ty khi đang truy cập hệ thống nội bộ.
- Báo ngay cho IT khi mất thiết bị đã cài VPN để thu hồi khoá.
- Khi nghỉ việc, quyền VPN bị thu hồi cùng tài khoản theo IT-ACC-002.

## 7. Trách nhiệm

- **Nhân viên**: bảo quản khoá, thiết bị và tuân thủ quy định.
- **Quản lý trực tiếp**: xác nhận nhu cầu truy cập là chính đáng.
- **Phòng IT**: quản trị máy chủ VPN, cấp và thu hồi khoá, giám sát nhật ký kết nối, luân phiên khoá định kỳ.

## 8. Giám sát và nhật ký

IT ghi nhật ký thời điểm kết nối, ngắt kết nối và địa chỉ IP nguồn, lưu trữ phục vụ điều tra an toàn thông tin. Nhật ký không ghi nội dung dữ liệu truyền qua. Kết nối bất thường như đăng nhập từ vị trí lạ hoặc nhiều phiên cùng lúc sẽ bị khoá tạm thời và IT liên hệ xác minh.

## 9. Câu hỏi thường gặp

**Hỏi: Công ty dùng giao thức VPN nào?**
Đáp: WireGuard.

**Hỏi: Cần mở cổng nào trên mạng?**
Đáp: Cổng 51820 (UDP).

**Hỏi: Một phiên VPN kéo dài được bao lâu?**
Đáp: Tối đa 12 giờ, sau đó phải kết nối lại.

**Hỏi: Tôi có thể dùng máy cá nhân không?**
Đáp: Chỉ khi IT đã kiểm tra và phê duyệt thiết bị.

**Hỏi: Tôi làm ở văn phòng có cần bật VPN không?**
Đáp: Không. Mạng văn phòng đã là mạng nội bộ.

**Hỏi: Tôi liên hệ ai khi gặp lỗi?**
Đáp: Gửi email it-support@saomai.vn hoặc tạo yêu cầu trên cổng hỗ trợ IT.

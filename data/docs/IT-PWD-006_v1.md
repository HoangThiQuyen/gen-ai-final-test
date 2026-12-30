# Quy định mật khẩu và xác thực hai lớp

Mã tài liệu: IT-PWD-006
Phiên bản: 1
Ngày hiệu lực: 01/01/2025
Phòng ban phụ trách: Công nghệ thông tin (IT)
Phạm vi: Công khai toàn công ty

## 1. Giới thiệu

### 1.1. Mục đích

Quy định này đặt ra yêu cầu về mật khẩu và xác thực hai lớp (MFA, multi-factor authentication) cho mọi tài khoản của Công ty Cổ phần Phần mềm Sao Mai (Sao Mai). Mật khẩu yếu hoặc bị lộ là một trong những nguyên nhân phổ biến nhất gây ra sự cố an toàn thông tin. Việc thống nhất yêu cầu giúp giảm rủi ro cho dữ liệu của công ty và của khách hàng SaoMai POS.

### 1.2. Phạm vi áp dụng

Quy định áp dụng cho tất cả nhân viên, thực tập sinh, cộng tác viên và bên thứ ba có tài khoản trên hệ thống của công ty, gồm email công ty, hệ thống tri thức nội bộ, VPN, công cụ quản lý mã nguồn, hệ thống CRM và các ứng dụng nội bộ khác.

### 1.3. Định nghĩa

- **Mật khẩu:** chuỗi ký tự bí mật dùng để chứng minh danh tính.
- **Xác thực hai lớp (MFA):** yêu cầu thêm một yếu tố ngoài mật khẩu, ví dụ mã tạm thời từ ứng dụng trên điện thoại.
- **Cụm mật khẩu (passphrase):** mật khẩu gồm nhiều từ ghép lại, dài và dễ nhớ.
- **Trình quản lý mật khẩu:** phần mềm lưu và tạo mật khẩu an toàn.

## 2. Yêu cầu về mật khẩu

### 2.1. Độ dài và độ phức tạp

Mật khẩu tài khoản công ty phải có **tối thiểu 12 ký tự**. Ngoài độ dài, mật khẩu cần đáp ứng:

- Có chữ hoa, chữ thường và chữ số.
- Nên có ít nhất một ký tự đặc biệt.
- Không chứa họ tên, tên đăng nhập, ngày sinh hoặc số điện thoại của bạn.
- Không chứa tên công ty, tên sản phẩm hoặc các từ phổ biến như "matkhau", "password".
- Không dùng chuỗi liên tiếp hoặc lặp lại như "123456789012", "aaaaaaaaaaaa".

### 2.2. Gợi ý tạo mật khẩu dễ nhớ

Cụm mật khẩu gồm bốn đến năm từ không liên quan, thêm số và ký tự đặc biệt, thường vừa dài vừa dễ nhớ. Ví dụ định dạng: "TraiCay-Xe9-MuaThu-Bien!" (đây chỉ là ví dụ, tuyệt đối không dùng làm mật khẩu thật).

### 2.3. Không dùng lại mật khẩu

- Không dùng mật khẩu công ty cho tài khoản cá nhân như mạng xã hội, mua sắm trực tuyến.
- Không dùng lại mật khẩu cũ khi đổi mật khẩu mới.
- Mỗi hệ thống không đăng nhập một lần (không dùng SSO) cần có mật khẩu riêng.

### 2.4. Bảo quản mật khẩu

- Không chia sẻ mật khẩu qua email, chat hoặc điện thoại, kể cả với đồng nghiệp hoặc người tự nhận là nhân viên IT.
- Không ghi mật khẩu ở nơi người khác có thể thấy.
- Có thể dùng trình quản lý mật khẩu do phòng IT phê duyệt.
- IT sẽ không bao giờ hỏi mật khẩu của bạn.

## 3. Chu kỳ đổi mật khẩu

### 3.1. Quy định chung

Nhân viên phải **đổi mật khẩu mỗi 180 ngày**. Hệ thống sẽ nhắc trước hạn đổi bằng email và thông báo khi đăng nhập. Nếu quá hạn, tài khoản có thể bị buộc đổi mật khẩu ngay lần đăng nhập kế tiếp.

### 3.2. Đổi mật khẩu ngoài chu kỳ

Bạn phải đổi mật khẩu ngay lập tức, không chờ chu kỳ, trong các trường hợp sau:

- Nghi ngờ mật khẩu bị lộ hoặc có người biết.
- Đã nhập mật khẩu vào trang web hoặc email đáng ngờ.
- Thiết bị đang đăng nhập bị mất hoặc bị đánh cắp.
- Phòng IT yêu cầu sau một sự cố an toàn thông tin.

### 3.3. Khóa tài khoản

Khi nhập sai mật khẩu nhiều lần liên tiếp, tài khoản sẽ tạm khóa để chống dò mật khẩu. Bạn liên hệ it@saomai.vn hoặc dùng chức năng đặt lại mật khẩu tự phục vụ sau khi xác minh danh tính.

## 4. Xác thực hai lớp (MFA)

### 4.1. Yêu cầu bắt buộc

**Xác thực hai lớp là bắt buộc** đối với toàn bộ tài khoản công ty, không có ngoại lệ về chức danh. Nhân viên mới bật MFA ngay trong ngày đầu đi làm cùng với bộ phận IT.

### 4.2. Phương thức được chấp nhận

| Phương thức | Mức độ ưu tiên | Ghi chú |
| --- | --- | --- |
| Ứng dụng tạo mã xác thực trên điện thoại | Khuyến nghị | Mã thay đổi liên tục, không cần sóng điện thoại |
| Khóa bảo mật vật lý | Rất tốt | Dành cho tài khoản quản trị |
| Thông báo đẩy qua ứng dụng công ty | Chấp nhận | Cần xác nhận cẩn thận mỗi lần |
| Tin nhắn SMS | Chỉ dùng dự phòng | Kém an toàn hơn các cách còn lại |

### 4.3. Quy tắc sử dụng MFA

- Không chia sẻ mã xác thực với bất kỳ ai, kể cả người xưng là IT.
- Nếu nhận thông báo đăng nhập mà bạn không thực hiện, hãy từ chối và báo ngay cho security@saomai.vn, đồng thời đổi mật khẩu.
- Lưu mã khôi phục ở nơi an toàn.
- Khi đổi điện thoại, thông báo cho IT để chuyển đăng ký MFA trước khi bỏ máy cũ.

### 4.4. Mất thiết bị MFA

Nếu mất điện thoại hoặc khóa bảo mật, bạn báo ngay cho it@saomai.vn hoặc hotline IT nội bộ. IT sẽ xác minh danh tính, vô hiệu hóa thiết bị cũ và hướng dẫn đăng ký lại. Quá trình này có thể cần xác nhận từ quản lý trực tiếp.

## 5. Tài khoản đặc biệt

### 5.1. Tài khoản quản trị

Tài khoản quản trị hệ thống chỉ do phòng IT nắm giữ, tách biệt với tài khoản làm việc hằng ngày, dùng khóa bảo mật vật lý và được ghi nhật ký đầy đủ.

### 5.2. Tài khoản dịch vụ

Tài khoản dùng cho ứng dụng tự động phải có người chịu trách nhiệm cụ thể. Thông tin xác thực của chúng lưu trong kho bí mật được phê duyệt, không đưa vào mã nguồn hoặc tài liệu.

### 5.3. Tài khoản bên thứ ba

Tài khoản cấp cho đối tác phải có thời hạn, giới hạn quyền và bật MFA như nhân viên.

## 6. Trách nhiệm và xử lý vi phạm

### 6.1. Trách nhiệm

- **Nhân viên:** tạo mật khẩu đạt yêu cầu, đổi đúng hạn, bật MFA, không chia sẻ thông tin đăng nhập.
- **Quản lý:** nhắc nhở nhóm và bảo đảm nhân viên mới hoàn tất MFA.
- **Phòng IT:** triển khai kiểm tra kỹ thuật, nhắc đổi mật khẩu, hỗ trợ khi có sự cố.

### 6.2. Xử lý vi phạm

Việc cố tình chia sẻ mật khẩu, dùng chung tài khoản hoặc né tránh MFA là vi phạm chính sách an toàn thông tin (IT-SEC-004) và có thể bị xử lý theo nội quy lao động.

## 7. Câu hỏi thường gặp

**Mật khẩu của tôi cần dài ít nhất bao nhiêu ký tự?**
Tối thiểu 12 ký tự.

**Bao lâu tôi phải đổi mật khẩu một lần?**
Mỗi 180 ngày. Hệ thống sẽ nhắc trước hạn.

**Tôi có bắt buộc dùng MFA không?**
Có. MFA bắt buộc với mọi tài khoản công ty.

**Tôi quên mật khẩu thì làm sao?**
Dùng chức năng đặt lại mật khẩu hoặc gửi email it@saomai.vn. Với việc gấp, gọi hotline IT nội bộ trong GEN-ORG-004.

**Có thể dùng chung mật khẩu cho nhiều hệ thống công ty không?**
Không nên. Nếu một hệ thống bị lộ, kẻ tấn công có thể thử mật khẩu đó ở các hệ thống khác.

**Người tự xưng IT gọi điện hỏi mật khẩu của tôi?**
Từ chối và báo cho security@saomai.vn. IT không bao giờ hỏi mật khẩu.

## 8. Tài liệu liên quan

- Chính sách an toàn thông tin: IT-SEC-004
- Quy trình cấp và thu hồi tài khoản: IT-ACC-002
- Đầu mối liên hệ: GEN-ORG-004

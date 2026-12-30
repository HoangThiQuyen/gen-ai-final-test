# Kế hoạch khôi phục thảm hoạ

Mã tài liệu: IT-DRP-007

Phiên bản: 1

Ngày hiệu lực: 01/06/2025

Phòng ban phụ trách: Công nghệ thông tin (IT)

Phạm vi: Hạn chế - chỉ quản lý phòng Công nghệ thông tin

**TÀI LIỆU MẬT.** Chỉ quản lý phòng IT và quản trị viên được đọc. Không chia sẻ ra ngoài.

## 1. Mục đích và phạm vi

### 1.1. Mục đích

Kế hoạch này mô tả cách Công ty Cổ phần Phần mềm Sao Mai khôi phục các hệ thống công nghệ thông tin quan trọng khi xảy ra thảm hoạ, tức là sự kiện làm mất khả năng hoạt động của trung tâm dữ liệu chính hoặc nhiều hệ thống trọng yếu cùng lúc. Mục tiêu là giữ cho dịch vụ SaoMai POS của khách hàng chuỗi bán lẻ tiếp tục hoạt động và hạn chế tối đa mất dữ liệu.

### 1.2. Phạm vi áp dụng

- Các hệ thống trọng yếu: dịch vụ SaoMai POS (ứng dụng và cơ sở dữ liệu), dịch vụ xác thực, cổng thanh toán tích hợp, email công ty, kho mã nguồn.
- Các thảm hoạ như hoả hoạn, ngập lụt, mất điện kéo dài tại trung tâm dữ liệu, hỏng hạ tầng lưu trữ, tấn công mã độc diện rộng.
- Các sự cố thông thường được xử lý theo IT-INC-003, không kích hoạt kế hoạch này.

### 1.3. Định nghĩa

- **Thảm hoạ**: sự kiện nghiêm trọng làm gián đoạn dịch vụ trọng yếu vượt khả năng xử lý thông thường.
- **RTO (Recovery Time Objective)**: thời gian tối đa cho phép để khôi phục dịch vụ kể từ lúc xảy ra gián đoạn.
- **RPO (Recovery Point Objective)**: lượng dữ liệu tối đa có thể mất, tính bằng khoảng thời gian trước thời điểm gián đoạn.
- **Site dự phòng**: địa điểm và hạ tầng sẵn sàng tiếp nhận dịch vụ khi site chính hỏng.


## 2. Mục tiêu khôi phục

### 2.1. Các chỉ số cam kết

| Chỉ số | Giá trị | Ý nghĩa |
| --- | --- | --- |
| RTO | 4 giờ | Dịch vụ trọng yếu phải hoạt động lại trong tối đa 4 giờ |
| RPO | 1 giờ | Mất dữ liệu tối đa 1 giờ gần nhất |
| Site dự phòng | Hà Nội | Đặt tại khu vực Cầu Giấy, Hà Nội |

Tóm tắt: **RTO 4 giờ; RPO 1 giờ; site dự phòng ở Hà Nội.**

### 2.2. Giải thích

- **RTO 4 giờ**: kể từ lúc Giám đốc IT tuyên bố thảm hoạ, các hệ thống trọng yếu phải được khôi phục và hoạt động trên site dự phòng trong tối đa 4 giờ.
- **RPO 1 giờ**: dữ liệu cơ sở dữ liệu SaoMai POS được sao chép liên tục sang site dự phòng, bảo đảm khi chuyển đổi chỉ mất tối đa 1 giờ dữ liệu. Đây là cơ chế sao chép riêng, bổ sung cho các bản sao lưu hằng ngày mô tả tại IT-BAK-005.
- **Site dự phòng ở Hà Nội**: vì trung tâm dữ liệu chính được đặt tại khu vực TP.HCM, site dự phòng ở Hà Nội nằm cách xa về địa lý, giảm rủi ro cả hai nơi cùng gặp sự cố do một nguyên nhân khu vực.

### 2.3. Phân cấp hệ thống

1. **Nhóm 1 (khôi phục trong RTO 4 giờ)**: SaoMai POS, dịch vụ xác thực, cổng thanh toán tích hợp.
2. **Nhóm 2 (khôi phục trong 1 ngày làm việc)**: email công ty, kho mã nguồn, hệ thống quản lý khách hàng.
3. **Nhóm 3 (khôi phục khi nhóm 1 và 2 ổn định)**: hệ thống chấm công, kho tài liệu nội bộ, môi trường thử nghiệm.


## 3. Tổ chức ứng phó

### 3.1. Đội khôi phục thảm hoạ

| Vai trò | Trách nhiệm | Người thay thế |
| --- | --- | --- |
| Chỉ huy khôi phục (Giám đốc IT) | Tuyên bố thảm hoạ, ra quyết định chuyển site | Trưởng nhóm hạ tầng |
| Trưởng nhóm hạ tầng | Chuyển đổi mạng, máy chủ, lưu trữ | Kỹ sư hạ tầng cấp cao |
| Trưởng nhóm cơ sở dữ liệu | Khôi phục dữ liệu, kiểm tra toàn vẹn | Quản trị cơ sở dữ liệu dự phòng |
| Trưởng nhóm an toàn thông tin | Đánh giá nguyên nhân, ngăn lây lan | Kỹ sư bảo mật |
| Điều phối truyền thông | Thông báo nội bộ và khách hàng | Đại diện chăm sóc khách hàng |

Danh sách liên hệ khẩn cấp của từng vai trò được lưu ở bản in trong tủ khoá tại hai văn phòng và ở kho tài liệu có phân quyền, được cập nhật mỗi quý.

### 3.2. Tiêu chí tuyên bố thảm hoạ

Giám đốc IT tuyên bố thảm hoạ khi thoả mãn một trong các điều kiện:

- Trung tâm dữ liệu chính ngừng hoạt động và dự kiến không khôi phục được trong vòng 1 giờ.
- Dữ liệu sản xuất của SaoMai POS bị hỏng hoặc bị mã hoá diện rộng.
- Sự cố mức P1 theo IT-INC-003 không có hướng khắc phục sau 2 giờ và đe doạ vượt RTO.

### 3.3. Truyền thông

Điều phối truyền thông thông báo cho Ban Giám đốc trong vòng 30 phút kể từ khi tuyên bố, cho nhân viên qua kênh dự phòng không phụ thuộc hạ tầng chính và cho khách hàng bị ảnh hưởng bằng thông báo trạng thái dịch vụ.


## 4. Quy trình khôi phục

### 4.1. Các bước chính

1. **Đánh giá và tuyên bố**: xác nhận quy mô, ra quyết định kích hoạt kế hoạch.
2. **Triệu tập đội**: gọi các vai trò theo danh sách liên hệ khẩn cấp.
3. **Cô lập**: nếu nghi ngờ mã độc, ngắt kết nối hệ thống bị ảnh hưởng để ngăn lây lan.
4. **Chuyển sang site dự phòng Hà Nội**: kích hoạt máy chủ, chuyển đổi bản sao cơ sở dữ liệu thành bản chính, cập nhật bản ghi DNS để đưa lưu lượng sang site mới.
5. **Kiểm tra**: chạy bộ kiểm thử chức năng cho SaoMai POS gồm đăng nhập, bán hàng, in hoá đơn, đồng bộ.
6. **Thông báo dịch vụ đã khôi phục**: cập nhật trang trạng thái và thông báo nội bộ.
7. **Giám sát tăng cường**: theo dõi hiệu năng và lỗi trong 24 giờ đầu.

### 4.2. Quay lại site chính

Sau khi site chính được sửa và kiểm tra ổn định, Giám đốc IT lên kế hoạch quay lại trong khung giờ ít ảnh hưởng nhất, đồng bộ dữ liệu ngược lại và thông báo trước cho khách hàng.

### 4.3. Dữ liệu ngoài khoảng RPO

Với dữ liệu phát sinh trong khoảng tối đa 1 giờ trước gián đoạn có thể chưa kịp sao chép, đội cơ sở dữ liệu phối hợp với chăm sóc khách hàng giúp khách hàng đối soát giao dịch bị thiếu dựa trên nhật ký ứng dụng và dữ liệu từ thiết bị bán hàng.


## 5. Kiểm thử, bảo trì và câu hỏi thường gặp

### 5.1. Diễn tập

- Diễn tập chuyển site đầy đủ mỗi năm một lần, thường vào quý ba, trong khung giờ đã báo trước cho khách hàng.
- Diễn tập tình huống trên bàn mỗi nửa năm cho đội khôi phục.
- Thử khôi phục sao lưu mỗi quý theo IT-BAK-005, đo thời gian và so với RTO.
- Mỗi lần diễn tập có báo cáo kết quả, bài học và hành động cải tiến.

### 5.2. Bảo trì kế hoạch

Kế hoạch được rà soát ít nhất mỗi năm một lần và khi có thay đổi lớn về hạ tầng, hệ thống hoặc nhân sự đội khôi phục. Mọi thay đổi được ghi vào lịch sử phiên bản và được Giám đốc IT phê duyệt.

### 5.3. Bảo mật tài liệu

Tài liệu chứa thông tin hạ tầng trọng yếu nên chỉ quản lý phòng IT và quản trị viên được đọc. Không in, chụp hoặc chuyển tiếp ngoài kho tài liệu có phân quyền.

### 5.4. Câu hỏi thường gặp

**Hỏi: RTO của công ty là bao lâu?**
Đáp: 4 giờ.

**Hỏi: RPO là bao nhiêu?**
Đáp: 1 giờ, nghĩa là tối đa mất 1 giờ dữ liệu.

**Hỏi: Site dự phòng đặt ở đâu?**
Đáp: Ở Hà Nội.

**Hỏi: Ai tuyên bố thảm hoạ?**
Đáp: Giám đốc IT, hoặc người thay thế khi vắng mặt.

**Hỏi: Một sự cố P1 thông thường có kích hoạt kế hoạch này không?**
Đáp: Không. Chỉ khi đáp ứng tiêu chí tại mục 3.2.

**Hỏi: Bản sao lưu hằng ngày có đáp ứng RPO 1 giờ không?**
Đáp: Không đủ một mình. RPO 1 giờ đạt được nhờ sao chép dữ liệu liên tục sang site dự phòng, còn sao lưu hằng ngày là lớp bảo vệ bổ sung.

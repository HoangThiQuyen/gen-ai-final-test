# Công ty giả lập: Công ty Cổ phần Phần mềm Sao Mai

> Toàn bộ là dữ liệu hư cấu, chỉ dùng cho đồ án. Không có người, số liệu hay hợp đồng thật.

- **Tên:** Công ty Cổ phần Phần mềm Sao Mai (Sao Mai Software JSC), gọi tắt **Sao Mai**
- **Ngành:** làm phần mềm quản lý bán hàng (SaaS) cho chuỗi bán lẻ vừa và nhỏ
- **Trụ sở:** Quận 3, TP.HCM. Văn phòng phụ ở Cầu Giấy, Hà Nội
- **Quy mô:** khoảng 180 nhân viên
- **Ngày tham chiếu cho eval:** `AS_OF_DATE=2026-11-01`. Mọi câu hỏi "đang hiệu lực" đều tính theo ngày này.

## 3 phòng ban

| Mã | Phòng ban | Loại tài liệu chính |
| --- | --- | --- |
| `HR` | Nhân sự | Nội quy, nghỉ phép, lương thưởng, phúc lợi, tuyển dụng, đánh giá năng lực |
| `Sales` | Kinh doanh | Bảng giá, chính sách chiết khấu, quy trình bán hàng, hoa hồng, kịch bản tư vấn |
| `IT` | Công nghệ thông tin | An toàn thông tin, cấp quyền tài khoản, VPN, sao lưu, xử lý sự cố |

## 6 tài khoản seed

Mật khẩu demo chung: `123456` (chỉ để demo, seed.py hash bằng bcrypt).

| Username | Họ tên | Phòng ban | Role | Dùng để test |
| --- | --- | --- | --- | --- |
| `admin` | Trần Quốc Bảo | IT | admin | Xem tất cả, upload, quản lý user |
| `thu.hr` | Phạm Minh Thu | HR | manager | Đọc tài liệu HR `restricted` (bảng lương) |
| `lan.hr` | Nguyễn Thị Lan | HR | employee | Hỏi chính sách HR, bị chặn ở HR `restricted` |
| `hung.sales` | Lê Văn Hùng | Sales | manager | Đọc tài liệu Sales `restricted` (biên lợi nhuận) |
| `minh.sales` | Trần Đức Minh | Sales | employee | Ca bảo mật chính: cố đọc tài liệu HR |
| `khoa.it` | Võ Đăng Khoa | IT | employee | Phòng không có manager: IT `restricted` chỉ admin đọc được |

Email đăng nhập có dạng `<username>@saomai.vn`, ví dụ `lan.hr@saomai.vn`.

## Quy tắc quyền (nhắc lại từ plan)

- `admin`: xem tất cả.
- `public`: ai đăng nhập cũng xem được.
- `department`: chỉ người **cùng phòng ban** với tài liệu.
- `restricted`: **cùng phòng ban** và role là **manager**.

## Ma trận quyền: 6 tài khoản × 7 loại tài liệu

✅ = đọc được, ❌ = bị chặn (không thấy trong chat, mở URL thì 403).

| Tài khoản | public | HR dept | HR restricted | Sales dept | Sales restricted | IT dept | IT restricted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `admin` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `thu.hr` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `lan.hr` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `hung.sales` | ✅ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ |
| `minh.sales` | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| `khoa.it` | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |

Ma trận này có 42 ô, sẽ thành unit test `permissions.py` ở Phase 2 (6 user × 3 mức visibility × phòng ban).

## Ví dụ tài liệu cho từng ô (chi tiết ở manifest.csv, bước 2)

| Loại | Ví dụ |
| --- | --- |
| public | Sổ tay nhân viên, lịch nghỉ lễ 2026, giới thiệu sản phẩm |
| HR dept | Chính sách nghỉ phép, quy trình tuyển dụng, quy chế đánh giá |
| HR restricted | Khung lương theo cấp bậc, quy chế thưởng Tết |
| Sales dept | Bảng giá gói dịch vụ, quy trình xử lý đơn hàng |
| Sales restricted | Biên lợi nhuận theo gói, mức chiết khấu tối đa cho đại lý |
| IT dept | Hướng dẫn VPN, quy trình cấp tài khoản, xử lý sự cố |
| IT restricted | Kế hoạch khôi phục thảm hoạ, danh sách hệ thống trọng yếu |

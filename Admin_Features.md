# Chi Tiết Chức Năng Của Trang Quản Trị (Admin Panel) - Hệ Thống Rạp Chiếu Phim

Dưới đây là tài liệu tổng hợp toàn bộ các chức năng và thiết lập được định nghĩa trong file `admin.py` dành cho trang quản trị của hệ thống.

## 1. Tính năng Tùy chỉnh Dùng chung (ActionButtonsMixin)
Đây là một Mixin đặc biệt được áp dụng cho các Model quan trọng (Phim, Phòng chiếu, Suất chiếu, Đặt vé) để tăng trải nghiệm UI/UX cho quản trị viên:
- **Nút Thao Tác Nhanh (Inline Actions):** Bổ sung thêm một cột "Thao tác" trên bảng danh sách, hiển thị 3 nút bấm trực quan: `Xem chi tiết`, `Sửa`, `Xóa` kèm theo icon.
- **Tính năng Xóa Hàng Loạt (Bulk Action):** Thêm chức năng `Xóa TẤT CẢ bản ghi (Nguy hiểm)` vào menu thả xuống Actions. Khi chọn, hệ thống sẽ xóa sạch toàn bộ bản ghi của bảng đó và hiện thông báo màu vàng (Warning).

---

## 2. Quản lý Phim (Movie)
- **Hiển thị danh sách:** Tên phim, Độ tuổi giới hạn (P, C13, C16, C18), Ngày khởi chiếu, Điểm đánh giá (vote average) và cột Nút Thao Tác.
- **Tìm kiếm:** Có thể gõ tìm kiếm theo Tên phim, Tên đạo diễn, và Danh sách diễn viên.
- **Bộ lọc:** Lọc phim theo giới hạn độ tuổi và ngày khởi chiếu.
- **Điền tự động (Prepopulated):** Trường `slug` (đường dẫn chuẩn SEO) sẽ tự động được điền dựa trên lúc gõ Tên phim.
- **Phân trang:** Mỗi trang giới hạn hiển thị 20 bộ phim.

## 3. Quản lý Thể loại (Genre)
- **Hiển thị danh sách:** Tên thể loại.
- **Tìm kiếm:** Gõ tìm kiếm theo tên thể loại.

## 4. Quản lý Phòng chiếu & Ghế (Room & Seat)
- **Phòng chiếu (Room):**
  - Hiển thị danh sách: Tên phòng, Tổng số ghế và cột Nút Thao tác.
  - Tìm kiếm theo Tên phòng.
  - **Inlines (Lồng ghép):** Cho phép admin có thể thêm/xóa/sửa danh sách các Ghế (`Seat`) trực tiếp ngay bên trong trang chỉnh sửa Phòng chiếu (rất tiện lợi thay vì phải qua bảng Ghế làm thủ công).
- **Ghế (Seat):**
  - Hiển thị danh sách: Tên phòng, Dãy ghế (Row), Số ghế (Number), Loại ghế (Thường, VIP, Couple).
  - Tìm kiếm theo Tên phòng và Dãy ghế.
  - Bộ lọc: Lọc theo Tên phòng và Loại ghế.
  - Tối ưu hóa chọn: Ô chọn Phòng chiếu được làm theo dạng Autocomplete (Gõ chữ để tìm thay vì xổ menu dài).

## 5. Quản lý Suất chiếu (Showtime)
- **Hiển thị danh sách:** Tên phim, Tên phòng, Thời gian bắt đầu, Định dạng (2D/3D/IMAX), Giá gốc, và Nút thao tác.
- **Bộ lọc:** Lọc theo Phòng chiếu, Định dạng hình ảnh và Định dạng phụ đề/lồng tiếng.
- **Tìm kiếm:** Tìm kiếm theo Tên phim và Tên phòng.
- **Tối ưu hóa chọn:** Ô chọn Phim và Phòng chiếu được hiển thị dạng Autocomplete.
- **Phân loại theo lịch (Date Hierarchy):** Hiển thị thêm thanh điều hướng thời gian (năm/tháng/ngày) phía trên cùng để lọc suất chiếu cực nhanh theo Thời gian chiếu.

## 6. Quản lý Dịch vụ / Bắp nước (Service)
- **Hiển thị danh sách:** Tên dịch vụ (Tên combo/bắp nước) và Giá tiền.
- **Tìm kiếm:** Theo Tên dịch vụ.

## 7. Quản lý Khuyến mãi (Promotion)
- **Hiển thị danh sách:** Mã code, Tỉ lệ giảm giá (%), Thời gian bắt đầu, Thời gian kết thúc.
- **Bộ lọc:** Lọc theo thời gian bắt đầu và kết thúc.
- **Tìm kiếm:** Tìm theo mã code.

## 8. Quản lý Đánh giá (Review) & Yêu thích (Favorite)
- **Đánh giá (Review):**
  - Hiển thị danh sách: Người dùng, Phim, Số sao, Thời gian đánh giá.
  - Bộ lọc: Số lượng sao, Tên phim.
  - Tìm kiếm: Tên người dùng và Tên phim.
  - Autocomplete: Chọn người dùng và chọn phim dễ dàng.
- **Yêu thích (Favorite):**
  - Hiển thị danh sách: Người dùng, Phim yêu thích, Thời gian thêm.
  - Tìm kiếm: Theo Tên người dùng và Tên phim.

## 9. Quản lý Đặt vé (Booking)
- **Hiển thị danh sách:** Tên người dùng, Tên phim (lấy thông qua suất chiếu), Danh sách mã ghế, Tổng tiền, Trạng thái (Đã thanh toán/Chờ/Hủy), Thời gian tạo, Nút thao tác.
- **Bộ lọc:** Lọc đơn hàng theo Trạng thái và Thời gian tạo đơn.
- **Tìm kiếm:** Có thể tìm vé bằng Tên Username, Tên phim, hoặc Số điện thoại của khách đặt.
- **Inlines (Lồng ghép dịch vụ):** Admin có thể quản lý chi tiết khách hàng mua những Bắp/Nước (BookingService) nào ngay bên trong hóa đơn vé đó.
- **Tối ưu hóa chọn:** Các trường User, Showtime, Promotion hỗ trợ Autocomplete gõ để tìm.
- **Trường Chỉ đọc (Read-only):** Tổng tiền và Thời gian tạo là các trường không thể tự sửa bằng tay để đảm bảo tính minh bạch kế toán.
- **Phân loại lịch sử:** Tích hợp thanh Date Hierarchy để lọc doanh thu/hóa đơn nhanh theo ngày tháng năm.

## 10. Quản lý Hồ sơ thành viên (UserProfile)
- **Hiển thị danh sách:** Tên người dùng (Tài khoản gốc), Điểm tích lũy, Hạng thành viên (Standard, VIP, Platinum).
- **Bộ lọc:** Lọc khách hàng theo Hạng thành viên.
- **Tìm kiếm:** Tìm theo Username hoặc Email của khách.
- **Tối ưu hóa chọn:** Hỗ trợ Autocomplete trường User liên kết.

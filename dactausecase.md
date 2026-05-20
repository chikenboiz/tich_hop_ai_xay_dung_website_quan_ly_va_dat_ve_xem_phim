# ĐẶC TẢ USE CASE HỆ THỐNG QUẢN LÝ RẠP CHIẾU PHIM (CINEMAPRO)

Tài liệu này đặc tả chi tiết toàn bộ các Ca sử dụng (Use Case - UC) trong hệ thống CinemaPro, dựa trên các phân hệ đã được xây dựng hoàn chỉnh bao gồm: Website Khách hàng (Public Web), Quầy bán vé & Kiểm soát (POS & Check-in), Trang quản lý (Manager Dashboard) và Trang quản trị tối ưu (Admin Panel).

---

## MỤC LỤC
1. [Biểu đồ Use Case tổng quát (Mermaid)](#1-biểu-đồ-use-case-tổng-quát)
2. [Danh sách các Actor và Use Case](#2-danh-sách-các-actor-và-use-case)
3. [Đặc tả chi tiết các Use Case quan trọng](#3-đặc-tả-chi-tiết-các-use-case-quan-trọng)
   - [UC-01: Đặt vé và Chọn ghế Trực tuyến (Khách hàng)](#uc-01-đặt-vé-và-chọn-ghế-trực-tuyến)
   - [UC-02: Thanh toán trực tuyến qua cổng MoMo (Khách hàng)](#uc-02-thanh-toán-trực-tuyến-qua-cổng-momo)
   - [UC-03: Chatbot AI tư vấn và Gợi ý Phim cá nhân hóa (Khách hàng)](#uc-03-chatbot-ai-tư-vấn-và-gợi-ý-phim-cá-nhân-hóa)
   - [UC-04: Bán vé và Combo bắp nước tại quầy (Nhân viên POS)](#uc-04-bán-vé-và-combo-bắp-nước-tại-quầy)
   - [UC-05: Kiểm soát vé vào cửa - Check-in (Nhân viên POS/Check-in)](#uc-05-kiểm-soát-vé-vào-cửa---check-in)
   - [UC-06: Chốt doanh thu và Bàn giao ca (Nhân viên POS)](#uc-06-chốt-doanh-thu-và-bàn-giao-ca)
   - [UC-07: Phê duyệt hoàn vé (Quản lý rạp)](#uc-07-phê-duyệt-hoàn-vé)
   - [UC-08: Thiết lập và Kiểm tra xung đột Suất chiếu (Quản trị viên)](#uc-08-thiết-lập-và-kiểm-tra-xung-đột-suất-chiếu)

---

## 1. Biểu đồ Use Case tổng quát

```mermaid
graph TD
    %% Tác nhân (Actors)
    Customer((Khách hàng))
    POSStaff((Nhân viên POS))
    Manager((Quản lý rạp))
    Admin((Quản trị viên))

    %% Phân hệ Khách hàng
    subgraph Public_Web ["Phân hệ Website Khách hàng (Online)"]
        UC_ViewShowtime[Xem phim & Lịch chiếu]
        UC_BookSeat[Đặt vé & Chọn ghế trực tuyến]
        UC_PayMoMo[Thanh toán qua MoMo Sandbox]
        UC_ReviewMovie[Đánh giá & Nhận xét phim]
        UC_GoogleAuth[Đăng nhập bằng Google Account]
        UC_Profile[Quản lý hồ sơ & Điểm tích lũy]
        UC_AIChatbot[Tương tác Chatbot AI Gemini]
    end

    %% Phân hệ Nhân viên POS
    subgraph POS_System ["Phân hệ POS & Check-in tại quầy"]
        UC_POSBook[Bán vé & Chọn ghế tại quầy]
        UC_POSCombo[Bán combo bắp nước]
        UC_POSRegister[Tạo/Tra cứu tài khoản tại quầy]
        UC_Checkin[Check-in vé qua QR/Barcode/SĐT]
        UC_ShiftReport[Báo cáo giao dịch & Chốt ca]
    end

    %% Phân hệ Quản lý
    subgraph Manager_Dashboard ["Phân hệ Quản lý rạp (Manager)"]
        UC_KPI[Theo dõi Dashboard doanh thu & KPIs]
        UC_ApproveRefund[Duyệt yêu cầu hủy/hoàn vé]
        UC_StaffManage[Quản lý ca & phân quyền nhân viên]
        UC_Broadcast[Gửi thông báo nội bộ]
    end

    %% Phân hệ Admin
    subgraph Admin_Panel ["Phân hệ Quản trị hệ thống (Admin)"]
        UC_ManageMovie[Quản trị Phim & Suất chiếu]
        UC_ManageRoom[Cấu hình Phòng, Ghế & Giá vé]
        UC_BulkDelete[Thao tác xóa nhanh & Bulk Action]
    end

    %% Mối liên kết Actor -> Use Case
    Customer --> UC_ViewShowtime
    Customer --> UC_BookSeat
    Customer --> UC_PayMoMo
    Customer --> UC_ReviewMovie
    Customer --> UC_GoogleAuth
    Customer --> UC_Profile
    Customer --> UC_AIChatbot

    POSStaff --> UC_POSBook
    POSStaff --> UC_POSCombo
    POSStaff --> UC_POSRegister
    POSStaff --> UC_Checkin
    POSStaff --> UC_ShiftReport

    Manager --> UC_KPI
    Manager --> UC_ApproveRefund
    Manager --> UC_StaffManage
    Manager --> UC_Broadcast

    Admin --> UC_ManageMovie
    Admin --> UC_ManageRoom
    Admin --> UC_BulkDelete
```

---

## 2. Danh sách các Actor và Use Case

### 2.1 Các Actor chính:
- **Khách hàng (Customer):** Đối tượng sử dụng dịch vụ trực tuyến để tra cứu phim, đặt giữ chỗ, thanh toán, quản lý tài khoản và tương tác AI.
- **Nhân viên POS (POS Staff):** Nhân sự trực tiếp tại rạp xử lý bán vé, bán bắp nước, check-in khách hàng vào phòng chiếu và bàn giao tiền mặt.
- **Quản lý rạp (Manager):** Người điều hành rạp chiếu phim, kiểm soát tài chính ca, phê duyệt hoàn trả tiền vé và quản lý lịch trực.
- **Quản trị viên (Admin):** Người nắm giữ quyền cao nhất, cấu hình danh mục dữ liệu thô, suất chiếu, phòng và giám sát cơ sở dữ liệu.

### 2.2 Bảng tổng hợp Danh sách Use Case:
| Phân hệ | ID UC | Tên Use Case | Tác nhân chính (Actor) | Trạng thái trong Code |
| :--- | :--- | :--- | :--- | :--- |
| **Public Web** | UC-01 | Xem phim & Lịch chiếu (Bộ lọc Thể loại, Ngày) | Khách hàng | Đã hoàn thiện |
| | UC-02 | Đặt vé & Chọn ghế trực tuyến (transaction lock) | Khách hàng | Đã hoàn thiện |
| | UC-03 | Thanh toán trực tuyến qua MoMo Sandbox | Khách hàng | Đã tích hợp thật |
| | UC-04 | Đánh giá & Viết nhận xét phim (1 - 5 Sao) | Khách hàng | Đã hoàn thiện |
| | UC-05 | Đăng nhập/Đăng ký qua Google (Allauth) | Khách hàng | Đã hoàn thiện |
| | UC-06 | Quản lý Hồ sơ, Điểm tích lũy & Hạng thành viên | Khách hàng | Đã hoàn thiện |
| | UC-07 | Tư vấn & gợi ý phim cá nhân hóa bằng Gemini AI | Khách hàng | Đã hoàn thiện |
| **POS & Check-in**| UC-08 | Bán vé & Chọn ghế trực quan tại quầy | Nhân viên POS | Đã hoàn thiện |
| | UC-09 | Bán combo bắp nước đồng bộ giá VND | Nhân viên POS | Đã hoàn thiện |
| | UC-10 | Tra cứu SĐT & Tạo tài khoản khách hàng tại quầy| Nhân viên POS | Đã hoàn thiện |
| | UC-11 | Check-in kiểm soát vé (QR Code/Barcode/Booking ID)| Nhân viên POS | Đã hoàn thiện |
| | UC-12 | Thống kê giao dịch ca & Chốt bàn giao ca trực | Nhân viên POS | Đã hoàn thiện |
| **Manager** | UC-13 | Giám sát Dashboard doanh thu rạp (Chart.js) | Quản lý rạp | Đã kết nối Backend |
| | UC-14 | Phê duyệt/Từ chối yêu cầu hoàn vé trực tiếp | Quản lý rạp | Đã kết nối Backend |
| | UC-15 | Điều phối ca làm việc & Quản lý nhân viên POS | Quản lý rạp | Đã kết nối Backend |
| | UC-16 | Phát thông báo nội bộ toàn hệ thống | Quản lý rạp | Đã kết nối Backend |
| **Admin Panel** | UC-17 | Quản lý danh mục (Phim, Phòng, Suất chiếu, Vé) | Quản trị viên | Đã tối ưu Jazzmin |
| | UC-18 | Xử lý Bulk Action (Xóa toàn bộ dữ liệu kèm cảnh báo)| Quản trị viên | Đã cấu hình Mixin |

---

## 3. Đặc tả chi tiết các Use Case quan trọng

### UC-01: Đặt vé và Chọn ghế Trực tuyến

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Đặt vé và Chọn ghế Trực tuyến** |
| **Mã số** | UC-01 |
| **Tác nhân (Actor)** | Khách hàng (Đã đăng nhập) |
| **Mô tả tóm tắt** | Cho phép khách hàng thực hiện chọn suất chiếu của phim yêu thích, chọn vị trí ghế trống mong muốn theo thời gian thực trên sơ đồ phòng chiếu và xác nhận đặt vé. |
| **Tiền điều kiện** | Khách hàng đã đăng nhập tài khoản thành công vào hệ thống. Phim lựa chọn phải có lịch chiếu còn trống chỗ. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Khách hàng xem chi tiết phim và nhấn nút "Đặt vé ngay".<br>2. Hệ thống hiển thị modal chứa danh sách suất chiếu của phim được gom nhóm theo Ngày chiếu và Định dạng (2D, 3D, IMAX).<br>3. Khách hàng lựa chọn suất chiếu mong muốn.<br>4. Hệ thống hiển thị sơ đồ ghế ngồi của Phòng chiếu tương ứng.<br>5. Khách hàng click chọn các ghế trống trên sơ đồ (Ghế VIP hàng D-G có giá cao hơn, Ghế đôi hàng J, Ghế thường).<br>6. Hệ thống tự động tính giá vé tạm tính dựa trên định dạng suất chiếu và loại ghế được chọn.<br>7. Khách hàng nhấn "Tiếp tục".<br>8. Hệ thống bắt đầu phiên giao dịch giữ chỗ tạm thời (Transaction Lock) với trạng thái đơn đặt là `PENDING` nhằm chống đặt trùng ghế.<br>9. Hệ thống chuyển hướng khách hàng sang trang Chọn dịch vụ bắp nước (Combo). |
| **Luồng ngoại lệ / rẽ nhánh** | **Tình huống 5a: Ghế vừa chọn đã bị khách hàng khác đặt giữ chỗ trước**<br>- *Hệ thống kiểm tra cơ sở dữ liệu và phát hiện xung đột ghế.*<br>- *Hệ thống gửi cảnh báo popup lên màn hình: "Ghế [X] đã bị đặt mất rồi!".*<br>- *Hệ thống yêu cầu khách hàng chọn ghế khác hoặc reload sơ đồ.* |

---

### UC-02: Thanh toán trực tuyến qua cổng MoMo

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Thanh toán trực tuyến qua cổng MoMo** |
| **Mã số** | UC-02 |
| **Tác nhân (Actor)** | Khách hàng |
| **Mô tả tóm tắt** | Khách hàng thực hiện thanh toán hóa đơn vé kèm combo bắp nước qua cổng thanh toán điện tử MoMo (Sandbox hoặc giả lập). |
| **Tiền điều kiện** | Khách hàng đã hoàn tất việc đặt ghế (UC-01) và chọn xong dịch vụ combo bắp nước. Đơn đặt vé đang ở trạng thái `PENDING`. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Hệ thống hiển thị trang Tóm tắt hóa đơn bao gồm thông tin: phim, phòng chiếu, suất chiếu, số ghế, combo bắp nước, tổng tiền.<br>2. Khách hàng nhập thông tin liên hệ (Họ tên, SĐT, Email), nhập mã Khuyến mãi (nếu có).<br>3. Khách hàng chọn phương thức thanh toán là "Cổng thanh toán MoMo" và nhấn nút "Thanh toán".<br>4. Hệ thống tính toán lại tổng số tiền cuối cùng (trừ đi chiết khấu khuyến mãi nếu mã hợp lệ) và gọi MoMo API để tạo giao dịch.<br>5. Hệ thống nhận đường dẫn thanh toán từ MoMo và chuyển hướng khách hàng sang trang thanh toán của MoMo (hoặc trang giả lập Momo Simulation).<br>6. Khách hàng thực hiện quét mã QR MoMo và xác nhận thanh toán thành công.<br>7. MoMo API gửi tín hiệu IPN (Instant Payment Notification) về webhook hệ thống (được định tuyến thông qua Ngrok).<br>8. Hệ thống xác minh chữ ký giao dịch, cập nhật trạng thái đơn đặt vé từ `PENDING` sang `CONFIRMED`, đồng thời ghi nhận mã giao dịch `momo_trans_id`.<br>9. Hệ thống tự động khởi tạo mã vé (`booking_code`), tạo mã QR Code chứa thông tin đặt vé và lưu vào thư mục phương tiện (`media/qrcodes/`).<br>10. Hệ thống hiển thị trang "Đặt vé thành công" chứa mã vé và mã QR cho khách hàng.<br>11. Một luồng nền xử lý gửi Email tự động chứa đầy đủ thông tin vé cùng file ảnh QR đính kèm đến Gmail của khách hàng. |
| **Luồng ngoại lệ / rẽ nhánh** | **Tình huống 6a: Khách hàng hủy thanh toán hoặc giao dịch thất bại tại cổng MoMo**<br>- *Cổng MoMo trả về kết quả lỗi (resultCode khác 0).*<br>- *Hệ thống ghi nhận thất bại, chuyển hướng khách hàng quay lại trang thanh toán kèm thông báo: "Thanh toán thất bại: [Lý do]".*<br>- *Trạng thái vé vẫn giữ là `PENDING` để khách hàng thanh toán lại hoặc tự động hủy sau khi hết hạn.* |

---

### UC-03: Chatbot AI tư vấn và Gợi ý Phim cá nhân hóa

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Chatbot AI tư vấn và Gợi ý Phim cá nhân hóa** |
| **Mã số** | UC-03 |
| **Tác nhân (Actor)** | Khách hàng, Google Gemini API |
| **Mô tả tóm tắt** | Khách hàng tương tác với Chatbot AI tích hợp trên giao diện để hỏi đáp thông tin rạp chiếu, phim ảnh, đồng thời nhận gợi ý danh sách phim cá nhân hóa dựa trên hành vi lịch sử. |
| **Tiền điều kiện** | Khách hàng phải đăng nhập hệ thống để sử dụng tính năng Chatbot nâng cao. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Khách hàng nhấp vào biểu tượng Chatbot ở góc phải màn hình, giao diện chat (modal) hiện ra.<br>2. Khách hàng gõ nội dung câu hỏi (Ví dụ: "Gợi ý cho tôi phim hành động hay tuần này").<br>3. Hệ thống tiếp nhận thông tin, gửi yêu cầu kèm ngữ cảnh lịch sử xem phim của tài khoản này lên Google Gemini API.<br>4. Gemini API phân tích và tạo câu trả lời phù hợp dựa trên kho dữ liệu phim thực tế của rạp.<br>5. Hệ thống hiển thị câu trả lời dạng Markdown trực tiếp trong khung chat cho khách hàng.<br>6. Đồng thời, tại Trang chủ, hệ thống chạy thuật toán phân tích lịch sử giao dịch thành công (Booking) và danh sách phim yêu thích (Favorite) của khách hàng để trích xuất 2 thể loại (Genre) được ưa thích nhất.<br>7. Hệ thống tiến hành gợi ý các phim thuộc thể loại đó chưa được xem, sắp xếp giảm dần theo điểm đánh giá trung bình (`vote_average`) tại mục "Phim Gợi Ý Cho Bạn". |
| **Luồng ngoại lệ / rẽ nhánh** | **Tình huống 1a: Khách hàng chưa đăng nhập tài khoản**<br>- *Khách hàng click vào chatbot.*<br>- *Hệ thống hiển thị thông báo yêu cầu đăng nhập trước khi trò chuyện.* |

---

### UC-04: Bán vé và Combo bắp nước tại quầy

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Bán vé và Combo bắp nước tại quầy** |
| **Mã số** | UC-04 |
| **Tác nhân (Actor)** | Nhân viên POS |
| **Mô tả tóm tắt** | Nhân viên POS thực hiện bán vé xem phim và bắp nước trực tiếp cho khách mua tại quầy. |
| **Tiền điều kiện** | Nhân viên POS đã đăng nhập tài khoản phân quyền `staff` và đang hoạt động trong ca trực. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Nhân viên POS chọn phim và suất chiếu khách hàng yêu cầu trên giao diện danh sách suất chiếu của quầy.<br>2. Hệ thống hiển thị sơ đồ ghế ngồi của suất chiếu được đồng bộ thời gian thực.<br>3. Nhân viên POS chọn các ghế trống theo yêu cầu của khách.<br>4. Nhân viên POS chuyển sang tab Combo, click trực tiếp vào hình ảnh hoặc nút tăng giảm để thêm bắp nước combo đi kèm với đơn giá chuẩn VND.<br>5. Nhân viên POS thực hiện tra cứu nhanh thông tin thành viên bằng cách nhập Số điện thoại khách hàng cung cấp.<br>6. Hệ thống kiểm tra: nếu tìm thấy tài khoản thành viên, hiển thị thông tin Điểm tích lũy, Hạng thành viên (VIP được giảm giá 20.000 VNĐ trực tiếp vào hóa đơn). Nếu không thấy, nhân viên có thể chọn tạo nhanh tài khoản mới.<br>7. Nhân viên POS nhấn chọn hình thức thanh toán (Tiền mặt / Quẹt thẻ / Chuyển khoản).<br>8. Nhân viên nhấn nút xác nhận "Thanh toán thành công".<br>9. Hệ thống cập nhật hóa đơn sang trạng thái `CONFIRMED`, in vé cứng kèm mã QR xác thực trực tiếp ra máy in hóa đơn. |
| **Luồng ngoại lệ / rẽ nhánh** | **Tình huống 5a: Không tìm thấy số điện thoại của khách hàng**<br>- *Hệ thống hiển thị nút "Tạo nhanh tài khoản".*<br>- *Nhân viên POS nhập Tên, SĐT, Email để đăng ký nhanh thẻ thành viên cho khách.*<br>- *Hệ thống tạo tài khoản mới và áp dụng điểm tích lũy ngay cho đơn hàng hiện tại.* |

---

### UC-05: Kiểm soát vé vào cửa - Check-in

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Kiểm soát vé vào cửa (Check-in)** |
| **Mã số** | UC-05 |
| **Tác nhân (Actor)** | Nhân viên POS/Check-in |
| **Mô tả tóm tắt** | Nhân viên kiểm soát thực hiện đối soát vé của khách khi vào cửa rạp bằng cách quét mã QR hoặc tìm kiếm thông tin thủ công. |
| **Tiền điều kiện** | Khách hàng xuất trình vé điện tử trên điện thoại hoặc vé giấy có chứa QR Code/Booking ID. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Nhân viên kiểm soát chọn suất chiếu tương ứng đang chuẩn bị chiếu trên hệ thống check-in.<br>2. Nhân viên đưa máy quét quét mã QR trên vé của khách (hoặc nhập thủ công mã Booking ID / Số điện thoại).<br>3. Hệ thống gửi yêu cầu xác thực API kiểm tra sự tồn tại và tính hợp lệ của mã đặt vé.<br>4. Hệ thống phản hồi thông tin: trạng thái vé hợp lệ, tên khách hàng, số lượng ghế đặt và vị trí ghế.<br>5. Nhân viên xác nhận cho khách vào phòng chiếu và bấm xác nhận check-in trên hệ thống.<br>6. Hệ thống chuyển đổi thuộc tính `is_checked_in` của Booking sang `True` và cập nhật trường `checked_in_at` bằng thời gian hiện tại.<br>7. Bộ đếm tiến độ vào phòng chiếu cập nhật số lượng (Ví dụ: "Đã vào: 45 / Tổng số: 100 ghế"). |
| **Luồng ngoại lệ / rẽ nhánh** | **Tình huống 4a: Mã vé không tồn tại hoặc thuộc suất chiếu khác**<br>- *Hệ thống phản hồi trạng thái lỗi: "Không tìm thấy Booking ID" hoặc hiển thị thông tin cảnh báo sai suất chiếu (Movie, Giờ chiếu, Phòng chiếu thực tế).*<br>- *Nhân viên POS từ chối check-in và hướng dẫn khách kiểm tra lại vé.*<br><br>**Tình huống 4b: Mã vé đã được check-in trước đó**<br>- *Hệ thống báo đỏ kèm dòng chữ: "Vé đã được sử dụng lúc [Giờ check-in trước đó]".*<br>- *Nhân viên POS thực hiện quy trình xử lý gian lận vé.* |

---

### UC-06: Chốt doanh thu và Bàn giao ca

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Chốt doanh thu và Bàn giao ca** |
| **Mã số** | UC-06 |
| **Tác nhân (Actor)** | Nhân viên POS |
| **Mô tả tóm tắt** | Cuối ca làm việc, nhân viên POS thực hiện kết xuất doanh thu bán vé, doanh thu combo, phân loại doanh thu tiền mặt để lập biên bản bàn giao số liệu thực tế cho ca tiếp theo. |
| **Tiền điều kiện** | Thời gian làm việc của nhân viên sắp kết thúc theo các khung ca cố định (Ca Sáng: 7h-12h, Ca Trưa: 12h-18h, Ca Tối: 18h-24h). |
| **Luồng sự kiện chính (Basic Flow)** | 1. Nhân viên truy cập phân hệ "Báo cáo & Chốt ca" trên giao diện POS.<br>2. Hệ thống tự động tính toán tổng số vé đã bán, tổng doanh thu combo bắp nước phát sinh trong khung giờ ca trực hiện tại của nhân viên.<br>3. Hệ thống hiển thị bảng phân loại: Doanh thu số (Thẻ/Momo) và Doanh thu Tiền mặt thực tế thu được.<br>4. Nhân viên POS kiểm đếm tiền mặt tại két và nhập số tiền mặt thực tế bàn giao vào form.<br>5. Nhân viên nhấn nút "Xác nhận chốt ca làm việc".<br>6. Hệ thống ghi nhận biên bản chốt ca trực vào cơ sở dữ liệu, gửi yêu cầu chờ duyệt bàn giao lên Manager và khóa giao dịch của tài khoản nhân viên đó trong ca này. |

---

### UC-07: Phê duyệt hoàn vé

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Phê duyệt hoàn vé** |
| **Mã số** | UC-07 |
| **Tác nhân (Actor)** | Quản lý rạp (Manager) |
| **Mô tả tóm tắt** | Quản lý rạp xem xét và phê duyệt hoặc từ chối các yêu cầu hoàn/hủy vé từ phía khách hàng hoặc nhân viên POS đề xuất tại quầy. |
| **Tiền điều kiện** | Có giao dịch đặt vé tồn tại trạng thái chờ hoàn tiền (`REFUND_PENDING`). Thời gian yêu cầu phải trước giờ chiếu tối thiểu 30 phút. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Quản lý truy cập vào mục "Duyệt hoàn vé" trên Manager Dashboard.<br>2. Hệ thống hiển thị danh sách các yêu cầu hoàn vé đang ở trạng thái Chờ duyệt (`REFUND_PENDING`) kèm thông tin: Mã vé, Tên khách hàng, Suất chiếu, Lý do hủy và Số tiền cần hoàn.<br>3. Quản lý nhấn xem chi tiết một yêu cầu.<br>4. Quản lý chọn một trong hai hành động: "Duyệt hoàn vé" hoặc "Từ chối".<br>5. Nếu chọn "Duyệt hoàn vé":<br>&nbsp;&nbsp;&nbsp;&nbsp;a. Nếu khách có tài khoản thành viên trực tuyến: Hệ thống cập nhật trạng thái Booking sang `REFUNDED` và cộng lại điểm tích lũy hoặc giá trị tiền tương đương vào tài khoản ví/điểm tích lũy.<br>&nbsp;&nbsp;&nbsp;&nbsp;b. Nếu khách vãng lai mua tại quầy: Hệ thống hướng dẫn nhân viên POS hoàn tiền mặt trực tiếp cho khách và cập nhật trạng thái Booking sang `REFUNDED`.<br>6. Nếu chọn "Từ chối hoàn vé": Quản lý nhập lý do từ chối. Hệ thống cập nhật trạng thái Booking sang `REFUND_REJECTED`. Vé vẫn giữ nguyên giá trị sử dụng. |

---

### UC-08: Thiết lập và Kiểm tra xung đột Suất chiếu

| Mục | Nội dung chi tiết |
| :--- | :--- |
| **Tên Use Case** | **Thiết lập và Kiểm tra xung đột Suất chiếu** |
| **Mã số** | UC-08 |
| **Tác nhân (Actor)** | Quản trị viên (Admin) |
| **Mô tả tóm tắt** | Admin thực hiện thêm mới suất chiếu cho phim tại các phòng chiếu, hệ thống tự động kiểm tra chống đè lịch chiếu. |
| **Tiền điều kiện** | Phim và Phòng chiếu (Room) đã được định nghĩa sẵn trong cơ sở dữ liệu. |
| **Luồng sự kiện chính (Basic Flow)** | 1. Admin truy cập trang Admin Panel, vào mục quản trị Suất chiếu (Showtime) và nhấn "Thêm Suất chiếu".<br>2. Admin chọn Phim, Phòng chiếu, Định dạng (2D/3D/IMAX), nhập Giá vé gốc và chọn Thời gian bắt đầu chiếu.<br>3. Admin nhấn nút "Lưu".<br>4. Hệ thống kích hoạt phương thức kiểm tra logic (`clean()` trong Model Showtime):<br>&nbsp;&nbsp;&nbsp;&nbsp;a. Xác định thời gian kết thúc dự kiến = Thời gian bắt đầu + Thời lượng phim.<br>&nbsp;&nbsp;&nbsp;&nbsp;b. Cộng thêm 25 phút dọn dẹp phòng (Buffer Time).<br>&nbsp;&nbsp;&nbsp;&nbsp;c. Truy vấn cơ sở dữ liệu để tìm các suất chiếu khác trong cùng phòng chiếu vào khoảng thời gian lân cận (+/- 1 ngày).<br>&nbsp;&nbsp;&nbsp;&nbsp;d. Đối soát xem có bất kỳ suất chiếu nào bị đè lấn khung giờ hoạt động hay không.<br>5. Nếu không phát hiện xung đột, hệ thống lưu bản ghi Suất chiếu thành công và hiển thị thông báo màu xanh. |
| **Luồng ngoại lệ / rẽ nhánh** | **Tình huống 5a: Phát hiện lịch chiếu bị trùng lặp hoặc không đủ thời gian dọn phòng**<br>- *Hệ thống ngăn chặn hành động lưu dữ liệu.*<br>- *Hệ thống hiển thị lỗi cảnh báo chi tiết: "Xung đột lịch chiếu! Suất này đè lên suất '[Tên Phim Trùng]' lúc [Giờ Trùng] (cần ít nhất 25p dọn phòng)."*<br>- *Admin điều chỉnh lại thời gian chiếu phù hợp.* |

---

Tài liệu Đặc tả Use Case này được thiết lập chuẩn theo mô hình dữ liệu thực tế đang chạy trên Django của dự án CinemaPro, hỗ trợ đắc lực cho việc viết báo cáo khóa luận tốt nghiệp và làm tài liệu hướng dẫn chuyển giao phần mềm.

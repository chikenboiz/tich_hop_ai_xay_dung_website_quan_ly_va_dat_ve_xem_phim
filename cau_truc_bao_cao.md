# Cấu trúc Báo cáo Khóa luận Tốt nghiệp

Dựa vào danh sách bạn cung cấp, cấu trúc tổng thể của bạn đã khá ổn định và theo sát một quy trình phát triển phần mềm chuẩn. Tuy nhiên, để bài báo cáo hoàn thiện, mang tính hàn lâm và chuyên nghiệp hơn, mình có **bổ sung thêm một số mục (được đánh dấu ➕)** mà các hội đồng bảo vệ khóa luận CNTT thường yêu cầu.

Dưới đây là cấu trúc chi tiết để bạn tham khảo và viết vào báo cáo:

---

## MỤC LỤC CHI TIẾT

**Trang bìa** ➕
**Trang phụ bìa** ➕
**Lời cam đoan** ➕ *(Khẳng định công trình do bạn tự làm, không sao chép)*
**Lời cảm ơn**
**Nhận xét của Giáo viên hướng dẫn**
**Nhận xét của Giáo viên phản biện** ➕ *(Thay vì chỉ ghi chung là Nhận xét gv)*
**Tóm tắt nội dung (Abstract)** ➕ *(Khoảng 1 trang tóm tắt ngắn gọn mục tiêu, phương pháp và kết quả đạt được)*
**Mục lục**
**Danh mục từ viết tắt** ➕ *(Rất cần thiết nếu bạn dùng nhiều từ như UC, KPI, UI, UX, v.v.)*
**Danh mục hình ảnh**
**Danh mục bảng biểu**

### Chương 1: Tổng quan nghiên cứu
1.1 Tổng quan vấn đề nghiên cứu và lí do chọn đề tài
1.2 Tên khóa luận tốt nghiệp
1.3 Đối tượng và phạm vi nghiên cứu
- **Đối tượng nghiên cứu:** Hệ thống quản lý rạp chiếu phim đa kênh (Web, POS, Manager) được triển khai bằng Django.
- **Phạm vi nghiên cứu:**
  - Các chức năng đặt vé, thanh toán, quản lý suất chiếu, và quản lý dịch vụ.
  - Tích hợp các công nghệ hỗ trợ: Django, PostgreSQL, MoMo API, Google Gemini AI, và **Ngrok** để công bố địa chỉ nội bộ cho webhook thanh toán (IPN).
  - Triển khai giao diện với thiết kế Glassmorphism, biểu đồ thống kê bằng Chart.js.
  - Kiểm thử toàn bộ luồng từ người dùng tới hệ thống thanh toán.
1.4 Mục tiêu đề tài

1.4.2 Mục tiêu cụ thể

| **Mục tiêu** | **Chi tiết** |
|--------------|--------------|
| **Khảo sát nghiệp vụ & Đặc tả hệ thống** | • Phân tích quy trình vận hành thực tế tại rạp chiếu phim (phân phối vé, đối soát doanh thu, chính sách hoàn vé, tích điểm).<br>• Xác định các yêu cầu phi chức năng (độ tin cậy, bảo mật, hiệu năng). |
| **Xác định & Đặc tả yêu cầu chức năng** | • Đối tượng: <br>  - **Khách hàng (Customer)** – đặt vé, xem lịch chiếu, thanh toán, nhận vé điện tử.<br>  - **Nhân viên bán vé (POS Staff)** – xử lý bán vé trực tiếp, quản lý dịch vụ (bắp, nước), in vé.<br>  - **Ban quản lý (Manager)** – thống kê, báo cáo, quản lý suất chiếu, dịch vụ, khuyến mãi.<br>  - **Quản trị viên (Admin)** – cấu hình hệ thống, quản lý người dùng, phân quyền.<br>• Mỗi tác nhân có các use‑case chi tiết được mô tả trong chương 3.2. |
| **Thiết kế kiến trúc phần mềm & giao diện** | • **Cơ sở dữ liệu**: Lược đồ ERD quan hệ (Booking, Showtime, Seat, Service, UserProfile, Promotion, …).<br>• **Kiến trúc tổng thể**: Mô hình MVT của Django, tách riêng các app `public`, `pos`, `manager`, `admin`.<br>• **Luồng giao diện**: Thiết kế Wireframe & prototype cho 4 phân hệ: <br>  - **Web Public** – trải nghiệm khách hàng (Glassmorphism, responsive).<br>  - **POS System** – giao diện nhanh, tối ưu thao tác tại quầy.<br>  - **Manager Dashboard** – biểu đồ thống kê (Chart.js), quản lý nội dung.<br>  - **Admin Panel** – sử dụng Jazzmin, quyền truy cập chi tiết. |
| **Xây dựng & tích hợp công nghệ lõi** | • **Backend**: Django 6.x + PostgreSQL, REST API (Django REST Framework).<br>• **Realtime**: WebSockets (Channels) để đồng bộ trạng thái ghế, tránh xung đột đặt đồng thời.<br>• **Ngrok**: Đưa địa chỉ nội bộ (`localhost:8000`) lên internet bằng domain tĩnh (`NGROK_DOMAIN`), hỗ trợ nhận webhook thanh toán (IPN) từ MoMo. |
| **Tích hợp cổng thanh toán MoMo** | • Gọi MoMo Sandbox API để tạo QR/URL thanh toán.<br>• Xử lý **IPN** (webhook) qua Ngrok → cập nhật trạng thái `paid`/`refunded` trong DB.<br>• Thực hiện **hoàn vé** tự động khi khách yêu cầu. |
| **Tích hợp Google Gemini AI** | • Xây dựng module chatbot thông minh (Django view → Gemini API).<br>• Phân tích dữ liệu lịch sử đặt vé, đánh giá để **gợi ý phim cá nhân hóa**.<br>• Cung cấp trợ giúp trực tiếp trong UI (modal chatbot). |
| **Kiểm thử, thực nghiệm & đánh giá** | • **Kiểm thử tích hợp (Integration Testing)** cho từng phân hệ (public, pos, manager, admin).<br>• **Kiểm thử tải (Load/Stress Testing)**: Đánh giá khả năng chịu tải của API và WebSocket khi đồng thời có hàng trăm yêu cầu đặt vé.<br>• **Kiểm thử bảo mật**: Kiểm tra CSRF, XSS, và bảo vệ endpoint IPN.<br>• **Đánh giá hiệu năng AI**: Độ chính xác đề xuất phim, thời gian phản hồi chatbot.<br>• **Báo cáo kết quả**: Thu thập số liệu, đưa ra đề xuất cải tiến trước khi triển khai thực tế. |
| **Tài liệu & Triển khai** | • Soạn hướng dẫn cài đặt, cấu hình môi trường (Docker‑compose), tài liệu API.<br>• Tạo **pipeline CI/CD** (GitHub Actions) để tự động chạy tests và deploy lên môi trường staging.<br>• Đảm bảo **độ tuân thủ** các tiêu chuẩn ISO/IEC 25010 (độ tin cậy, bảo mật, khả năng bảo trì). |


1.5 Nội dung nghiên cứu
1.6 Phương pháp nghiên cứu
**1.7 Ý nghĩa thực tiễn của đề tài** ➕ *(Đóng góp của phần mềm cho doanh nghiệp/xã hội)*

### Chương 2: Cơ sở lý thuyết và Công nghệ
*(Lưu ý: "Khảo sát bài toán" và "Giải pháp" có thể đưa vào chương 3, nhưng nếu bạn đặt ở chương 2 thì nên kết hợp với lý thuyết)*
2.1 Khảo sát bài toán
2.2 Giải pháp đề xuất
2.3 Các công nghệ sử dụng
&nbsp;&nbsp;&nbsp;&nbsp;**2.3.1 Ngôn ngữ lập trình:** Python (Backend), HTML5, CSS3 (phong cách Glassmorphism), JavaScript (Frontend tương tác).
&nbsp;&nbsp;&nbsp;&nbsp;**2.3.2 Framework:** Django (phiên bản 6.x, mô hình MVT).
&nbsp;&nbsp;&nbsp;&nbsp;**2.3.3 Hệ quản trị Cơ sở dữ liệu:** PostgreSQL.
&nbsp;&nbsp;&nbsp;&nbsp;**2.3.4 Các thư viện/API và công cụ hỗ trợ:**
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- **Django Jazzmin:** Tùy biến giao diện trang quản trị Admin.
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- **Django Allauth:** Quản lý xác thực người dùng, đăng nhập qua mạng xã hội (Google Login).
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- **MoMo API:** Tích hợp thanh toán trực tuyến (Sandbox), tạo mã QR xác nhận.
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- **Google GenAI (Gemini API):** Tích hợp Chatbot AI tư vấn và giải đáp khách hàng.
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- **Chart.js:** Vẽ biểu đồ thống kê trực quan trên Manager Dashboard.
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- **Ngrok:** Hỗ trợ public local server để nhận Webhook thanh toán (IPN).

### Chương 3: Phân tích và Thiết kế hệ thống
3.1 Phân tích và thiết kế sản phẩm
&nbsp;&nbsp;&nbsp;&nbsp;3.1.1 Khảo sát hiện trạng và quy trình nghiệp vụ (của rạp chiếu phim thực tế)
&nbsp;&nbsp;&nbsp;&nbsp;3.1.2 Phân tích yêu cầu hệ thống *(Yêu cầu chức năng và phi chức năng)* ➕
&nbsp;&nbsp;&nbsp;&nbsp;3.1.3 Phân quyền người dùng hệ thống *(Customer, POS Staff, Manager, Admin)* ➕ *(Làm rõ ý "phân khúc khách hàng" của bạn)*
&nbsp;&nbsp;&nbsp;&nbsp;3.1.4 Sơ đồ phân cấp chức năng *(BFD - Business Function Diagram)*
&nbsp;&nbsp;&nbsp;&nbsp;**3.1.5 Quy trình nghiệp vụ đề xuất** ➕ *(Vẽ lại luồng xử lý chính như: Luồng mua vé online, Luồng bán vé POS)*
3.2 Xác định Tác nhân và Ca sử dụng (Use Case) *(Đổi tên từ Đặc tả UC chi tiết vì mục này chỉ mới liệt kê)*
&nbsp;&nbsp;&nbsp;&nbsp;3.2.1 Danh sách các Actor (Tác nhân)
&nbsp;&nbsp;&nbsp;&nbsp;3.2.2 Danh sách các chức năng / Use Case
3.3 Biểu đồ và Đặc tả Use Case
&nbsp;&nbsp;&nbsp;&nbsp;3.3.1 Biểu đồ Use Case tổng quát
&nbsp;&nbsp;&nbsp;&nbsp;**3.3.2 Biểu đồ Use Case phân rã theo Actor** ➕ *(Biểu đồ UC cho Khách hàng, cho Quản lý, cho Nhân viên POS)*
&nbsp;&nbsp;&nbsp;&nbsp;3.3.3 Đặc tả các UC quan trọng *(Bao gồm: Tên UC, Actor, Tiền điều kiện, Luồng sự kiện chính, Luồng ngoại lệ)*
3.4 Biểu đồ tuần tự (Sequence Diagram) *(Cho các luồng chính như Đặt vé, Thanh toán)*
3.5 Biểu đồ hoạt động (Activity Diagram)
**3.6 Thiết kế Kiến trúc hệ thống** ➕ *(Ví dụ: Kiến trúc MVC/MVT của Django)*
3.7 Lược đồ Cơ sở dữ liệu (Database Design) *(Làm rõ tên "Lược đồ" của bạn)*
&nbsp;&nbsp;&nbsp;&nbsp;**3.7.1 Sơ đồ Thực thể - Mối liên kết (ERD)** ➕
&nbsp;&nbsp;&nbsp;&nbsp;**3.7.2 Thiết kế các bảng dữ liệu (Data Dictionary)** ➕
&nbsp;&nbsp;&nbsp;&nbsp;**3.7.3 Sơ đồ Lớp (Class Diagram)** ➕

### Chương 4: Triển khai và Kiểm thử
*(Có thể đổi tên từ "Lập trình kiểm thử" sang "Triển khai và Kiểm thử hệ thống")*
4.1 Giao diện người dùng (Khách hàng)
4.2 Giao diện nhân viên (POS)
4.3 Giao diện Quản lý (Manager Dashboard)
4.4 Giao diện Admin (Superuser/Jazzmin)
4.5 Kiểm thử hệ thống
&nbsp;&nbsp;&nbsp;&nbsp;**4.5.1 Phương pháp kiểm thử (Black-box, White-box...)** ➕
&nbsp;&nbsp;&nbsp;&nbsp;**4.5.2 Kịch bản kiểm thử (Test Cases)** ➕
&nbsp;&nbsp;&nbsp;&nbsp;**4.5.3 Kết quả kiểm thử và Đánh giá** ➕

### Chương 5: Kết luận và Hướng phát triển
5.1 Kết luận *(Những kết quả đạt được)*
5.2 Hạn chế của đề tài ➕ *(Nhìn nhận khách quan những gì chưa làm được)*
5.3 Hướng phát triển tương lai

**Tài liệu tham khảo**
**Phụ lục** ➕ *(Hướng dẫn cài đặt, Hướng dẫn sử dụng hoặc một số đoạn code thuật toán phức tạp)*

---

## 💡 Lời khuyên thêm cho bạn:
1. **Kiện toàn sơ đồ UML:** Các giáo viên thường soi rất kỹ phần Biểu đồ Use Case, Tuần tự và Lược đồ CSDL (ERD). Hãy chắc chắn rằng các biểu đồ này thống nhất với nhau (ví dụ: có UC Đặt vé thì phải có Sequence Diagram Đặt vé và CSDL phải có bảng Booking).
2. **Minh chứng Giao diện:** Ở Chương 4, khi chụp ảnh giao diện, nhớ thêm một đoạn mô tả ngắn bên dưới mỗi hình ảnh (ví dụ: Hình 4.1: Giao diện trang chủ - cho phép khách hàng xem các phim đang chiếu).
3. **Phần Tóm tắt (Abstract):** Đừng quên phần này ở đầu báo cáo, nó giúp hội đồng nắm bắt toàn bộ dự án của bạn chỉ trong vài phút.
4. **Phần Lược đồ (Mục 3.6, 3.7):** Bạn viết là "Lược đồ" và "Lược đồ chi tiết" trong cấu trúc cũ, mình đã đổi tên thành "Lược đồ Cơ sở dữ liệu" (ERD) và "Sơ đồ Lớp" cho rõ nghĩa chuyên ngành CNTT hơn.

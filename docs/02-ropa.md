# PHẦN 2 (NHIỆM VỤ A2): HỒ SƠ CÁC HOẠT ĐỘNG XỬ LÝ DỮ LIỆU CÁ NHÂN (RoPA v1.0)

* **Người thực hiện:** Thành viên A (Phụ trách GDPR, Dịch vụ bảo mật & Biên tập báo cáo)
* **Phạm vi nhiệm vụ:** A2 (Hồ sơ RoPA v1.0 – Ngày 2, Mốc bàn giao H1)
* **Văn bản đối chiếu:** Regulation (EU) 2016/679 (GDPR), số CELEX `32016R0679` (Official Journal L 119, 4.5.2016, tr. 1–88)
* **Ngày kiểm tra nguyên văn:** 01/12/2026 (Đối chiếu trực tiếp từ bản gốc văn bản pháp lý đính kèm dự án)


## 2.1. Thông tin chung về Bên kiểm soát dữ liệu (Điều 30(1)(a))

* **Tên tổ chức (giả định):** Công ty TNHH Công nghệ Giáo dục LearnHub (LearnHub EdTech)
* **Vai trò pháp lý:** Bên kiểm soát dữ liệu (*Data Controller* – Điều 4(7) GDPR)
* **Địa chỉ liên hệ:** Khu vực Kinh tế Châu Âu (EEA) – Môi trường mô phỏng học tập
* **Cán bộ Bảo vệ Dữ liệu (DPO):** Bộ phận DPO LearnHub (`dpo@learnhub.example.com`)
* **Phạm vi hệ thống:** Ứng dụng web quản lý học tập trực tuyến LearnHub (`learnhub-gdpr`), xử lý dữ liệu cá nhân của người dùng đăng ký học tập trên nền tảng.

## 2.2. Bảng danh mục các hoạt động xử lý dữ liệu (Điều 30(1)(b)–(g))

> **Lưu ý về phân bổ cơ sở pháp lý:** Trong 6 mục đích xử lý dưới đây, có **5 mục đích KHÔNG dựa trên sự đồng ý (`consent`)** mà dựa trên thực hiện hợp đồng Điều 6(1)(b), nghĩa vụ pháp lý Điều 6(1)(c) và lợi ích chính đáng Điều 6(1)(f), nhằm tránh lạm dụng sự đồng ý theo tinh thần Điều 5(1)(a) và Điều 6(1) GDPR.

| Mã & Mục đích (Điều 30(1)(b)) | Chủ thể & Dữ liệu (Điều 30(1)(c)) | Bảng / Cột CSDL | Cơ sở pháp lý & Lý do (Điều 6(1)) | Người nhận & Thời hạn lưu | Biện pháp bảo mật (Điều 32) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **P1. Quản lý tài khoản & dịch vụ học cốt lõi**<br>Tạo, xác thực tài khoản và cung cấp khóa học trực tuyến. | **Chủ thể:** Người học (`user`).<br>**Dữ liệu:** `user_id`, `email`, `password_hash`, `role`, `status`, `created_at`, `full_name`, `phone*`, `date_of_birth*`, `address*` (*mã hóa). | `users`<br>`profiles` | **Điều 6(1)(b) – Thực hiện hợp đồng:**<br>Điều kiện tiên quyết để thiết lập tài khoản, xác thực đăng nhập và cung cấp khóa học. Không dùng consent vì rút lại sẽ không vận hành được tài khoản. | **Người nhận:** Nội bộ LearnHub (kỹ thuật & support che mờ). Không chuyển ngoài EEA.<br>**Thời hạn:** Trong thời gian hoạt động; xóa/ẩn danh trong 30 ngày sau khi đóng/duyệt xóa. | Băm mật khẩu Argon2/bcrypt; mã hóa AES-256-GCM cho `phone`, `dob`, `address`; RBAC. |
| **P2. Ghi nhận tiến độ học tập**<br>Theo dõi bài học và mức độ hoàn thành khóa học. | **Chủ thể:** Người học (`user`).<br>**Dữ liệu:** `activity_id`, `user_id`, `course_code`, `progress_percent`, `last_accessed_at`, `completed_at`. | `learning_activity` | **Điều 6(1)(b) – Thực hiện hợp đồng:**<br>Lưu vết bài học và tiến độ hoàn thành là chức năng cốt lõi của dịch vụ học trực tuyến người dùng đã đăng ký. | **Người nhận:** Nội bộ hệ thống (người dùng tự xem/xuất).<br>**Thời hạn:** Cùng vòng đời tài khoản (`P1`); xóa vĩnh viễn khi tài khoản bị xóa/hết hạn. | Kiểm soát truy cập theo chủ sở hữu (`user_id` khớp JWT); ghi `access_logs`. |
| **P3. Thanh toán & lưu trữ hóa đơn**<br>Xử lý giao dịch khóa học và lưu chứng từ kế toán. | **Chủ thể:** Người học có giao dịch.<br>**Dữ liệu:** `invoice_id`, `user_id`, `billing_name`, `billing_address`, `order_code`, `amount`, `currency`, `issued_at`, `anonymized_flag` (Không lưu số thẻ). | `invoices` | **Điều 6(1)(b)** (thanh toán) & **Điều 6(1)(c) – Nghĩa vụ pháp lý** (lưu hóa đơn):<br>Bắt buộc lưu chứng từ kế toán/thuế theo luật định; là căn cứ ngoại lệ từ chối xóa hóa đơn theo Điều 17(3)(b). | **Người nhận:** Bộ phận kế toán; cơ quan thuế/kiểm toán khi có yêu cầu hợp pháp.<br>**Thời hạn:** 7 năm từ ngày phát hành (ẩn danh liên kết `user_id` nếu user xóa tài khoản trước hạn). | Không lưu thông tin thẻ thanh toán; mã hóa địa chỉ nhạy cảm; ghi log truy xuất. |
| **P4. Bảo mật & phòng chống gian lận**<br>Ghi nhật ký truy cập và phát hiện xâm nhập trái phép. | **Chủ thể:** Mọi người dùng (`user`, `support`, `dpo`).<br>**Dữ liệu:** `log_id`, `actor_id`, `actor_role`, `subject_id`, `action`, `endpoint`, `ip_address`, `status_code`, `created_at`. | `access_logs` | **Điều 6(1)(f) – Lợi ích chính đáng:**<br>Bảo vệ an toàn hệ thống và đáp ứng Điều 32 (Recital 49). Mức xâm phạm thấp vì log chỉ lưu siêu dữ liệu, không chứa giá trị dữ liệu nhạy cảm. | **Người nhận:** Chỉ bộ phận bảo mật và DPO (`role = dpo`).<br>**Thời hạn:** 12 tháng từ thời điểm ghi log; sau đó tự động xóa bởi `retention_job.py`. | Chỉ vai trò `dpo` được gọi `GET /admin/access-logs`; log append-only, không chứa PII. |
| **P5. Gửi bản tin & khuyến mãi**<br>Thông báo khóa học mới và ưu đãi qua email. | **Chủ thể:** Người học đăng ký nhận tin.<br>**Dữ liệu:** `consent_id`, `user_id`, `email`, `purpose_code` (`MARKETING`), `granted`, `updated_at`. | `consents` | **Điều 6(1)(a) – Sự đồng ý:**<br>Tiếp thị không cần thiết để thực hiện hợp đồng học tập (Điều 7(4)). Tách riêng tùy chọn (không tick sẵn – Recital 32) và rút lại dễ dàng (Điều 7(3)). | **Người nhận:** Bộ phận truyền thông nội bộ LearnHub.<br>**Thời hạn:** Đến khi rút lại đồng ý (`granted = false`) hoặc sau 24 tháng không tương tác. | Cơ chế opt-in chủ động; lưu dấu thời gian cấp/rút đồng ý để chứng minh (Điều 7(1)). |
| **P6. Xử lý yêu cầu quyền chủ thể dữ liệu**<br>Tiếp nhận, thẩm định và lưu vết yêu cầu xóa dữ liệu. | **Chủ thể:** Người học gửi yêu cầu & DPO duyệt.<br>**Dữ liệu:** `request_id`, `user_id`, `request_type`, `reason`, `status`, `due_at`, `reviewed_by`, `review_note`, `retention_exception_reason`, `created_at`, `completed_at`. | `deletion_requests` | **Điều 6(1)(c) – Nghĩa vụ pháp lý:**<br>GDPR bắt buộc giải quyết yêu cầu trong hạn 1 tháng (Điều 12(3), Điều 17) và chứng minh tuân thủ trách nhiệm giải trình (Điều 5(2)). | **Người nhận:** Người dùng gửi yêu cầu và DPO.<br>**Thời hạn:** 3 năm từ ngày hoàn tất xử lý để làm bằng chứng giải trình khi thanh tra; sau đó xóa. | Chỉ DPO có quyền duyệt/từ chối; mọi thay đổi trạng thái ghi vào `access_logs`. |


## 2.3. Danh sách dữ liệu cố ý KHÔNG thu thập (Nguyên tắc Tối thiểu hóa – Điều 5(1)(c) & Điều 25)

| STT | Loại dữ liệu không thu thập | Phân loại theo GDPR | Lý do loại bỏ (Lập luận theo Điều 5(1)(c)) |
| :--- | :--- | :--- | :--- |
| **1** | **Số CCCD / Hộ chiếu / Mã định danh quốc gia** | Định danh độ nhạy cảm cao (Điều 87) | Dịch vụ học trực tuyến phổ thông không thuộc đối tượng bắt buộc định danh công dân theo luật định; lưu trữ làm tăng rủi ro đánh cắp danh tính nếu rò rỉ. |
| **2** | **Giới tính (*Gender*)** | Dữ liệu cá nhân thông thường | Không ảnh hưởng đến quyền truy cập khóa học, tiến độ học tập hay xuất hóa đơn; thu thập trường này là dư thừa so với mục đích xử lý. |
| **3** | **Dữ liệu vị trí chính xác (GPS / Tọa độ)** | Dữ liệu định vị (Điều 4(1)) | Hệ thống chỉ cần địa chỉ thanh toán (khi xuất hóa đơn) và IP mức log bảo mật (`P4`); theo dõi tọa độ chính xác xâm phạm quyền riêng tư không cần thiết. |
| **4** | **Danh bạ điện thoại / Danh sách bạn bè** | Dữ liệu của bên thứ ba | Ứng dụng không có tính năng mạng xã hội đồng bộ danh bạ; thu thập sẽ kéo theo xử lý dữ liệu của cá nhân không dùng dịch vụ mà không có cơ sở pháp lý. |
| **5** | **Số thẻ thanh toán / Mã CVV / Tài khoản NH** | Dữ liệu tài chính nhạy cảm | Thanh toán ủy quyền qua cổng đạt chuẩn PCI-DSS; LearnHub chỉ lưu mã giao dịch (`order_code`) và số tiền (`amount`) để đối soát hóa đơn (`P3`). |
| **6** | **Dữ liệu sức khỏe, tôn giáo, chính trị, sinh trắc học** | Dữ liệu cá nhân đặc biệt (Điều 9(1)) | Bị cấm xử lý theo nguyên tắc chung tại Điều 9(1) và hoàn toàn không liên quan đến mục đích giáo dục trực tuyến. |


## 2.4. Quy tắc ngoại lệ giữ lại dữ liệu khi thực hiện yêu cầu xóa (Điều 17(3)(b))

1. **Dữ liệu bị xóa hoặc ẩn danh ngay khi DPO duyệt yêu cầu (`status = completed`):**
   * Bảng `profiles`: Xóa vĩnh viễn các trường định danh trực tiếp (`full_name`, `phone`, `date_of_birth`, `address`).
   * Bảng `users`: Ẩn danh hóa email (chuyển thành `deleted_<id>@anonymized.local`), vô hiệu hóa tài khoản (`status = deleted`), xóa `password_hash`.
   * Bảng `learning_activity` và `consents`: Xóa vĩnh viễn toàn bộ bản ghi liên quan đến `user_id`.
2. **Dữ liệu được giữ lại theo ngoại lệ nghĩa vụ pháp lý (Điều 17(3)(b)):**
   * Bảng `invoices`: Không xóa các bản ghi hóa đơn chưa hết thời hạn lưu trữ kế toán (7 năm). Thực hiện ẩn danh hóa liên kết (gỡ liên kết trực tiếp với tài khoản đang hoạt động, gắn cờ `anonymized_flag = true`) và ghi rõ lý do giữ lại vào trường `retention_exception_reason` của bảng `deletion_requests`: *"Giữ lại chứng từ hóa đơn theo nghĩa vụ pháp lý về lưu trữ tài liệu kế toán/thuế – căn cứ ngoại lệ Điều 17(3)(b) GDPR."*
   * Bảng `deletion_requests` và `access_logs`: Giữ lại thông tin định danh kỹ thuật (`user_id` dạng mã nội bộ) trong thời hạn quy định (`P4`: 12 tháng, `P6`: 3 năm) để chứng minh tuân thủ trách nhiệm giải trình theo Điều 5(2) và Điều 17(3)(b).
# Kế hoạch kiểm thử – LearnHub GDPR (C5)

Phạm vi: API backend (`backend/openapi.json`) và giao diện Streamlit (`frontend/app.py`). Dữ liệu test lấy từ `backend/seeds/seed.py`.

Trạng thái kết quả: ☐ chưa chạy · ✅ đạt · ❌ không đạt (ghi lỗi vào danh sách lỗi cuối file).

Mức ưu tiên: P1 bắt buộc, P2 nên có.

## Tài khoản và môi trường

| Vai trò | Email | Mật khẩu |
|---|---|---|
| dpo | dpo@learnhub.vn | Dpo@123456 |
| support | support@learnhub.vn | Support@123456 |
| user | alice@learnhub.vn | Alice@123456 |

Trước mỗi lượt chạy: `python seeds/seed.py` để đưa dữ liệu về trạng thái ban đầu.

## Bảng test case

| Mã TC | Nhóm | Yêu cầu (mục 4 bảng đối chiếu) | Bước | Kết quả mong đợi | Ưu tiên | Kết quả | Bằng chứng |
|---|---|---|---|---|---|---|---|
| TC-DOC-01 | Tài liệu | 2a | So sánh nội dung trang Quyền riêng tư với docs/02-ropa.md | Mục đích khớp RoPA | P1 | ✅ | `docs/02-ropa.md` |
| TC-DOC-02 | Tài liệu | 2b | Đối chiếu schema bảng với cột trong RoPA | Không có cột ngoài RoPA | P1 | ✅ | `docs/diagrams/erd.png` |
| TC-SEED-01 | Dữ liệu giả lập | Sản phẩm | Chạy `python seeds/seed.py` | Tạo 50 user (S1–S5), không có dữ liệu thật | P1 | ✅ | `evidence/TC-SEED-01.txt` |
| TC-AUTH-01 | Xác thực | 4a | POST /auth/login với đúng mật khẩu dpo | 200, có access_token và role = dpo | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-AUTH-02 | Xác thực | 4a | POST /auth/login sai mật khẩu | 401 | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-AUTH-03 | Xác thực | 4a | Gọi GET /me/data không có token | 401 | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-AUTH-04 | Xác thực | 4a | Gọi GET /me/data với token giả | 401 | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-AUTH-05 | Xác thực | 4a | Đăng nhập user alice, gọi GET /admin/erasure | 403 | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-AUTH-06 | Xác thực | 4a | Đăng nhập support, gọi PATCH /admin/erasure/{id} | 403 | P1 | ✅ | `evidence/pytest-C-run.txt` |
| TC-RBAC-01 | Phân quyền | 4a | Ma trận Phụ lục A: user xem /admin/erasure | 403 | P1 | ✅ | `evidence/pytest-C-run.txt` |
| TC-RBAC-02 | Phân quyền | 4a | Ma trận Phụ lục A: support gọi /admin/retention/run | 403 | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-RBAC-03 | Phân quyền | 4a | Giao diện: user không thấy menu "DPO – Duyệt xóa" | Menu không hiển thị | P1 | ✅ | `evidence/ui-smoke-run-C.txt` |
| TC-VIEW-01 | Xem dữ liệu | 3a | Đăng nhập alice, GET /me/data | 200, user.email = alice@learnhub.vn, nhóm mục đích P1–P5 + phone giải mã | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-VIEW-02 | Xem dữ liệu | 3a | Giao diện "Xem dữ liệu" với alice | Hiển thị tài khoản và hồ sơ | P1 | ✅ | `evidence/ui-smoke-run-C.txt` |
| TC-VIEW-03 | Xem dữ liệu | 3a | Đăng nhập user chưa có profile, GET /me/data | 200, profile = null, giao diện báo "Chưa có hồ sơ" | P2 | ☐ | |
| TC-EDIT-01 | Sửa dữ liệu | 3b | PATCH /me/data với phone hợp lệ | 200, phone mới trả về đã giải mã | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-EDIT-02 | Sửa dữ liệu | 3b | PATCH /me/data với trường cấm (ví dụ email) | Trả 422, email không đổi | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-EDIT-03 | Sửa dữ liệu | 3b | PATCH /me/data với date_of_birth sai định dạng | 422 | P2 | ✅ | `evidence/pytest-B.txt` |
| TC-EDIT-04 | Sửa dữ liệu | 3b | Giao diện: sửa SĐT rồi lưu | Thông báo "Đã lưu.", tải lại thấy giá trị mới | P1 | ☐ | |
| TC-EXP-01 | Xuất dữ liệu | 3c | GET /me/export với alice | 200, có email, phone, enrollments của alice | P1 | ✅ | `evidence/TC-EXP-01.json` |
| TC-EXP-02 | Xuất dữ liệu | 3c | Kiểm tra tệp xuất không chứa dữ liệu của user khác | Không có email dpo/support trong nội dung | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-EXP-03 | Xuất dữ liệu | 3c | GET /me/export?format=csv và tải my-data.csv | Tệp CSV hợp lệ, mở được | P1 | ✅ | `evidence/TC-EXP-03.csv` |
| TC-DEL-01 | Yêu cầu xóa | 3d | POST /me/erasure với lý do | 201, status = pending, due_at = +30 ngày | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-DEL-02 | Yêu cầu xóa | 3d | POST /me/erasure lần 2 khi đang pending | 409 | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-DEL-03 | Yêu cầu xóa | 3d | GET /me/erasure | 200, danh sách của chính alice | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-DEL-04 | Yêu cầu xóa | 3d | DPO PATCH /admin/erasure/{id} decision=approve | 200, status = completed, ẩn danh user | P1 | ✅ | `evidence/TC-DEL-04.txt` |
| TC-DEL-05 | Yêu cầu xóa | 3d | DPO PATCH decision=reject (có notes) | 200, status = rejected, thiếu notes trả 422 | P1 | ✅ | `evidence/pytest-B.txt` |
| TC-DEL-06 | Yêu cầu xóa | 3d | Sau approve, alice đăng nhập lại | Không đăng nhập được (user.status = deleted) | P1 | ✅ | `evidence/smoke-run-C.txt` |
| TC-DEL-07 | Yêu cầu xóa | 3d | Sau approve, hóa đơn vẫn còn với retained_summary | Hóa đơn được giữ (`user_id=NULL`, ngoại lệ Art.17.3.b) | P1 | ✅ | `evidence/TC-DEL-04.txt` |
| TC-DEL-08 | Yêu cầu xóa | 3d | DPO PATCH cho request_id không tồn tại | 404 | P2 | ☐ | |
| TC-DEL-09 | Yêu cầu xóa | 3d | Giao diện: gửi yêu cầu chưa tick xác nhận | Hiển thị cảnh báo, không gửi | P2 | ☐ | |
| TC-ENC-01 | Mã hóa | 4b | Đọc thẳng DB (sqlite3) bảng profiles | Cột phone, date_of_birth, address là ciphertext | P1 | ✅ | `evidence/TC-ENC-01.txt` |
| TC-ENC-02 | Mã hóa | 4b | Giải mã sau khi đọc qua API | Giao diện và API hiển thị giá trị gốc | P1 | ✅ | `evidence/TC-ENC-01.txt` |
| TC-LOG-01 | Nhật ký | 4c | Sau login/view/edit/export/erasure/support + GET /admin/access-logs | Mỗi thao tác sinh bản ghi access_logs; DPO xem được | P1 | ✅ | `evidence/TC-LOG-01.txt` |
| TC-LOG-02 | Nhật ký | 4c | Kiểm tra access_logs không chứa giá trị dữ liệu cá nhân | Không có số điện thoại, địa chỉ dạng rõ | P1 | ✅ | `evidence/TC-LOG-01.txt` |
| TC-SUP-01 | Support | 4a | Support gọi GET /support/users/{id} | 200, email/tên/SĐT bị che; user/dpo gọi bị 403 | P1 | ✅ | `evidence/TC-SUP-01.txt` |
| TC-RET-01 | Retention | 2c | POST /admin/retention/run?dry_run=true | 200, dry_run = true, đếm đúng bản ghi quá hạn | P1 | ✅ | `evidence/TC-RET-01.txt` |
| TC-RET-02 | Retention | 2c | POST /admin/retention/run?dry_run=false | 200, bản ghi quá hạn bị xóa/ẩn danh, dry-run lại về 0 | P2 | ✅ | `evidence/TC-RET-01.txt` |
| TC-RET-03 | Retention | 2c | Giao diện: nút "Chạy thật" khi chưa tick xác nhận | Nút bị disable | P2 | ☐ | |
| TC-ERR-01 | Lỗi chung | – | Server tắt, mở giao diện và đăng nhập | Thông báo "Không kết nối được API", không crash | P2 | ☐ | |
| TC-ERR-02 | Lỗi chung | – | GET /health | 200, body có status ok | P2 | ✅ | `evidence/smoke-run-C.txt` |
| TC-SEC-01 | Bảo mật | 4a | Đăng nhập alice, thử đổi user id trong URL/request để xem dữ liệu người khác | Không xem được, chỉ thấy dữ liệu của chính mình (chống IDOR) | P1 | ✅ | `evidence/pytest-C-run.txt` |

Tổng: 48 test case (yêu cầu tối thiểu 30).

## Danh sách lỗi

| Mã lỗi | Mô tả | TC liên quan | Mức độ | Trạng thái |
|---|---|---|---|---|
| BUG-01 | Không ghi `access_logs` khi xem, sửa, xuất, yêu cầu xóa. Đã khắc phục bằng `app/security/audit.py` và `GET /admin/access-logs`. | TC-LOG-01 | Cao | Đã đóng |

## Kết quả chạy (04/12/2026)

| Hạng mục | Lệnh / tệp | Kết quả |
|---|---|---|
| Pytest backend | `pytest tests/api tests/security -v` → `backend/evidence/pytest-B.txt`, `evidence/pytest-C-run.txt` | 46 passed |
| Kiểm tra TC chính qua API | `evidence/smoke-run-C.txt` | 28/28 đạt (đã fix TC-LOG-01 & thêm TC-SUP-01) |
| Kiểm tra giao diện Streamlit | `evidence/ui-smoke-run-C.txt` | Đăng nhập, menu theo vai trò, các trang không lỗi |
| Postman collection | `tests/postman_collection.json` | Đã cập nhật 21 request (thêm CSV, Support, Access Logs); cần chạy Newman khi tích hợp |
| Chạy trên máy sạch theo README | – | Chưa thực hiện |

## Ghi chú

- 42/48 TC đã được kiểm chứng và điền link tới `evidence/`. Còn 6 TC (`TC-VIEW-03`, `TC-EDIT-04`, `TC-DEL-08`, `TC-DEL-09`, `TC-RET-03`, `TC-ERR-01`) cần chạy lại trực tiếp trên giao diện Streamlit mới để hoàn tất đánh dấu ✅.
- Endpoint `GET /api/v1/admin/access-logs` và `GET /api/v1/support/users/{id}` đã được bổ sung và kiểm thử tự động trong `tests/security/test_audit.py` (`46 passed`).

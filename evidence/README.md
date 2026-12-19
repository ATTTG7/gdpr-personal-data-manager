# Bằng chứng kiểm thử

Đặt tên tệp theo mã test case trong `tests/test-plan.md`, ví dụ:

- `TC-EDIT-02.png` – ảnh màn hình khi sửa trường bị cấm
- `TC-ENC-01.txt` – kết quả đọc thẳng DB, cột phone là ciphertext
- `TC-RBAC-01.log` – log trả về 403

Thư mục này lưu bằng chứng do C thu thập ở INT-1 và INT-2. Bằng chứng của B (pytest) nằm trong `backend/evidence/`.

Mỗi tệp được liên kết từ cột "Bằng chứng" trong `docs/traceability.xlsx` (A quản lý).

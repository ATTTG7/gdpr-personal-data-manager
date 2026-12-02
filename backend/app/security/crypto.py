import base64
import os
from typing import Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag


class CryptoError(Exception):
    """Ngoại lệ chung cho các lỗi mã hóa/giải mã trường dữ liệu."""
    pass


# Danh sách 3 trường nhạy cảm bắt buộc mã hóa theo Phụ lục B
ENCRYPTED_PROFILE_FIELDS = ("phone", "date_of_birth", "address")
NONCE_SIZE = 12  # Chuẩn khuyến nghị cho AES-GCM (96-bit nonce)


def _get_master_key() -> bytes:
    """Đọc và giải mã khóa AES-256 (32 bytes) từ biến môi trường."""
    raw_key = os.getenv("FIELD_ENCRYPTION_KEY")
    if not raw_key:
        raise CryptoError("Biến môi trường FIELD_ENCRYPTION_KEY chưa được thiết lập.")

    try:
        key_bytes = base64.urlsafe_b64decode(raw_key.encode("utf-8"))
    except Exception as exc:
        raise CryptoError("FIELD_ENCRYPTION_KEY không đúng định dạng Base64.") from exc

    if len(key_bytes) != 32:
        raise CryptoError(
            f"Độ dài khóa không hợp lệ: cần 32 bytes (AES-256), nhận được {len(key_bytes)} bytes."
        )
    return key_bytes


def encrypt_field(plaintext: Optional[str], key: Optional[bytes] = None) -> Optional[str]:
    """
    Mã hóa một chuỗi bằng AES-256-GCM.
    - Mỗi lần gọi tự sinh một nonce 12 bytes ngẫu nhiên.
    - Trả về chuỗi Base64 gồm: [12 bytes nonce] + [ciphertext + 16 bytes auth tag].
    """
    if plaintext is None:
        return None
    if not isinstance(plaintext, str):
        raise TypeError("Dữ liệu đầu vào phải là kiểu str hoặc None.")

    aes_key = key if key is not None else _get_master_key()
    aesgcm = AESGCM(aes_key)
    nonce = os.urandom(NONCE_SIZE)

    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), associated_data=None)
    packed_payload = nonce + ciphertext_with_tag
    return base64.urlsafe_b64encode(packed_payload).decode("utf-8")


def decrypt_field(token: Optional[str], key: Optional[bytes] = None) -> Optional[str]:
    """
    Giải mã chuỗi Base64 đã mã hóa bằng AES-256-GCM.
    Báo lỗi CryptoError nếu sai khóa hoặc dữ liệu bị chỉnh sửa trái phép.
    """
    if token is None:
        return None
    if not isinstance(token, str):
        raise TypeError("Dữ liệu mã hóa phải là kiểu str hoặc None.")

    aes_key = key if key is not None else _get_master_key()
    try:
        packed_payload = base64.urlsafe_b64decode(token.encode("utf-8"))
        if len(packed_payload) <= NONCE_SIZE + 16:
            raise CryptoError("Dữ liệu ciphertext quá ngắn hoặc bị hỏng.")

        nonce = packed_payload[:NONCE_SIZE]
        ciphertext_with_tag = packed_payload[NONCE_SIZE:]

        aesgcm = AESGCM(aes_key)
        plaintext_bytes = aesgcm.decrypt(nonce, ciphertext_with_tag, associated_data=None)
        return plaintext_bytes.decode("utf-8")
    except InvalidTag as exc:
        raise CryptoError("Giải mã thất bại: sai khóa mã hóa hoặc dữ liệu đã bị sửa đổi.") from exc
    except CryptoError:
        raise
    except Exception as exc:
        raise CryptoError("Lỗi định dạng dữ liệu khi giải mã.") from exc


def encrypt_profile_dict(data: dict) -> dict:
    """Tiện ích tự động mã hóa 3 trường nhạy cảm trước khi lưu xuống DB (dùng cho B)."""
    result = data.copy()
    for field in ENCRYPTED_PROFILE_FIELDS:
        if field in result and result[field] is not None:
            result[field] = encrypt_field(result[field])
    return result


def decrypt_profile_dict(data: dict) -> dict:
    """Tiện ích tự động giải mã 3 trường nhạy cảm sau khi đọc từ DB (dùng cho B)."""
    result = data.copy()
    for field in ENCRYPTED_PROFILE_FIELDS:
        if field in result and result[field] is not None:
            result[field] = decrypt_field(result[field])
    return result
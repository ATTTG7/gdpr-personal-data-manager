import base64
import os
import pytest
from app.security.crypto import (
    CryptoError,
    decrypt_field,
    decrypt_profile_dict,
    encrypt_field,
    encrypt_profile_dict,
)


@pytest.fixture
def valid_env_key(monkeypatch):
    """Thiết lập khóa AES-256 hợp lệ tạm thời trong môi trường test."""
    key = base64.urlsafe_b64encode(os.urandom(32)).decode("utf-8")
    monkeypatch.setenv("FIELD_ENCRYPTION_KEY", key)
    return key


def test_encrypt_and_decrypt_roundtrip(valid_env_key):
    """Kiểm tra mã hóa và giải mã trả về đúng dữ liệu gốc (kể cả tiếng Việt có dấu)."""
    samples = [
        "0912345678",
        "2005-10-15",
        "Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội",
    ]
    for text in samples:
        cipher = encrypt_field(text)
        assert cipher != text
        assert decrypt_field(cipher) == text


def test_unique_nonce_produces_different_ciphertexts(valid_env_key):
    """Cùng một giá trị đầu vào nhưng mã hóa 2 lần phải ra 2 ciphertext khác nhau."""
    phone = "0987654321"
    cipher_1 = encrypt_field(phone)
    cipher_2 = encrypt_field(phone)

    assert cipher_1 != cipher_2
    assert decrypt_field(cipher_1) == phone
    assert decrypt_field(cipher_2) == phone


def test_decrypt_with_wrong_key_raises_error(monkeypatch):
    """Dùng sai khóa để giải mã phải ném ngoại lệ CryptoError."""
    key_a = base64.urlsafe_b64encode(os.urandom(32)).decode("utf-8")
    key_b = base64.urlsafe_b64encode(os.urandom(32)).decode("utf-8")

    monkeypatch.setenv("FIELD_ENCRYPTION_KEY", key_a)
    cipher = encrypt_field("123 Đường Láng, Hà Nội")

    monkeypatch.setenv("FIELD_ENCRYPTION_KEY", key_b)
    with pytest.raises(CryptoError, match="sai khóa"):
        decrypt_field(cipher)


def test_tampered_ciphertext_raises_error(valid_env_key):
    """Sửa 1 ký tự trong ciphertext phải bị GCM phát hiện và báo lỗi toàn vẹn."""
    cipher = encrypt_field("0901122334")
    tampered = cipher[:-2] + ("A" if cipher[-2] != "A" else "B") + cipher[-1]

    with pytest.raises(CryptoError):
        decrypt_field(tampered)


def test_missing_or_invalid_env_key(monkeypatch):
    """Thiếu biến môi trường hoặc khóa sai độ dài phải báo lỗi rõ ràng."""
    monkeypatch.delenv("FIELD_ENCRYPTION_KEY", raising=False)
    with pytest.raises(CryptoError, match="chưa được thiết lập"):
        encrypt_field("test")

    short_key = base64.urlsafe_b64encode(b"short_key_16_byt").decode("utf-8")
    monkeypatch.setenv("FIELD_ENCRYPTION_KEY", short_key)
    with pytest.raises(CryptoError, match="cần 32 bytes"):
        encrypt_field("test")


def test_profile_dict_helpers_and_none_values(valid_env_key):
    """Kiểm tra hàm tiện ích mã hóa/giải mã 3 trường profile và giữ nguyên giá trị None."""
    profile = {
        "user_id": 1,
        "full_name": "Nguyễn Văn A",  # Không mã hóa
        "phone": "0912345678",
        "date_of_birth": None,
        "address": "Thái Bình",
    }
    encrypted = encrypt_profile_dict(profile)
    assert encrypted["full_name"] == "Nguyễn Văn A"
    assert encrypted["phone"] != "0912345678"
    assert encrypted["date_of_birth"] is None
    assert encrypted["address"] != "Thái Bình"

    decrypted = decrypt_profile_dict(encrypted)
    assert decrypted == profile
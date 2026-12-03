"""
SQLAlchemy Models cho bảng users và profiles.

Lưu ý quan trọng:
- Model CHỈ ánh xạ cột DB, KHÔNG tự mã hóa/giải mã.
- Việc mã hóa/giải mã xảy ra ở tầng router (trước khi lưu, sau khi đọc).
- Cột phone/date_of_birth/address trong Profile lưu dạng ciphertext (đã mã hóa).
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


class User(Base):
    """Ánh xạ bảng `users`."""
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    email         = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    role          = Column(String, nullable=False, default="user")
    status        = Column(String, nullable=False, default="active")
    created_at    = Column(String)
    updated_at    = Column(String)

    # Quan hệ 1-1 với Profile
    # uselist=False → mỗi User chỉ có 1 Profile
    profile = relationship("Profile", back_populates="user", uselist=False)

    # Quan hệ 1-nhiều với ErasureRequest
    erasure_requests = relationship("ErasureRequest", back_populates="user",
                                    foreign_keys="ErasureRequest.user_id")


class Profile(Base):
    """Ánh xạ bảng `profiles`. Các trường nhạy cảm lưu dạng ciphertext."""
    __tablename__ = "profiles"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    user_id       = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    full_name     = Column(String)
    phone         = Column(Text)   # ciphertext — giải mã trước khi trả về API
    date_of_birth = Column(Text)   # ciphertext
    address       = Column(Text)   # ciphertext
    avatar_url    = Column(String)
    created_at    = Column(String)
    updated_at    = Column(String)

    # Quan hệ ngược về User
    user = relationship("User", back_populates="profile")

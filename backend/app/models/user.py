"""
SQLAlchemy Models cho bảng users, profiles và consents.

Lưu ý quan trọng:
- Model CHỈ ánh xạ cột DB, KHÔNG tự mã hóa/giải mã.
- Việc mã hóa/giải mã xảy ra ở tầng router (trước khi lưu, sau khi đọc).
- Cột phone/date_of_birth/address trong Profile lưu dạng ciphertext (đã mã hóa).
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.database import Base


class User(Base):
    """Ánh xạ bảng `users`."""
    __tablename__ = "users"

    id               = Column(Integer, primary_key=True, autoincrement=True)
    email            = Column(String, nullable=False, unique=True)
    password_hash    = Column(String, nullable=False)
    role             = Column(String, nullable=False, default="user")
    status           = Column(String, nullable=False, default="active")
    created_at       = Column(String)
    updated_at       = Column(String)
    closed_at        = Column(String)
    last_activity_at = Column(String)

    profile = relationship("Profile", back_populates="user", uselist=False)
    consents = relationship("Consent", back_populates="user", cascade="all, delete-orphan")
    erasure_requests = relationship(
        "ErasureRequest",
        back_populates="user",
        foreign_keys="ErasureRequest.user_id",
    )


class Profile(Base):
    """Ánh xạ bảng `profiles`. Các trường nhạy cảm lưu dạng ciphertext."""
    __tablename__ = "profiles"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    user_id       = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    full_name     = Column(String)
    phone         = Column(Text)   # ciphertext — giải mã trước khi trả về API
    date_of_birth = Column(Text)   # ciphertext
    address       = Column(Text)   # ciphertext
    created_at    = Column(String)
    updated_at    = Column(String)

    user = relationship("User", back_populates="profile")


class Consent(Base):
    """Ánh xạ bảng `consents` (P5 — sự đồng ý nhận bản tin/khuyến mãi)."""
    __tablename__ = "consents"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    user_id      = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    purpose      = Column(String, nullable=False, default="marketing")
    granted      = Column(Integer, nullable=False, default=0)
    granted_at   = Column(String)
    withdrawn_at = Column(String)

    __table_args__ = (UniqueConstraint("user_id", "purpose"),)

    user = relationship("User", back_populates="consents")

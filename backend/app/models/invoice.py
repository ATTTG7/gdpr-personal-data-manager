"""SQLAlchemy Models cho bảng invoices."""

from sqlalchemy import Column, Integer, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


class Invoice(Base):
    """Ánh xạ bảng `invoices`. billing_address lưu dạng ciphertext."""
    __tablename__ = "invoices"

    id               = Column(Integer, primary_key=True, autoincrement=True)
    user_id          = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    enrollment_id    = Column(Integer, ForeignKey("enrollments.id", ondelete="SET NULL"))
    amount           = Column(Float, nullable=False)
    billing_address  = Column(Text)   # ciphertext
    issued_at        = Column(Text)
    retain_until     = Column(Text)   # hạn giữ chứng từ (7 năm)
    retained_summary = Column(Text)   # tóm tắt ẩn danh giữ lại sau khi xóa

    user       = relationship("User")
    enrollment = relationship("Enrollment")

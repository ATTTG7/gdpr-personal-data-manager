"""SQLAlchemy Models cho bảng erasure_requests và access_logs."""

from sqlalchemy import Column, Integer, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


class ErasureRequest(Base):
    """
    Ánh xạ bảng `erasure_requests` — yêu cầu xóa dữ liệu (GDPR Art.17).
    Trạng thái: pending → approved/rejected → completed
    """
    __tablename__ = "erasure_requests"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    user_id      = Column(Integer, ForeignKey("users.id"), nullable=False)
    reason       = Column(Text)
    status       = Column(Text, nullable=False, default="pending")
    requested_at     = Column(Text)
    due_at           = Column(Text)
    decided_at       = Column(Text)
    decided_by       = Column(Integer, ForeignKey("users.id"))
    notes            = Column(Text)
    retained_summary = Column(Text)

    user = relationship("User", back_populates="erasure_requests",
                        foreign_keys=[user_id])
    decider = relationship("User", foreign_keys=[decided_by])


class AccessLog(Base):
    """Ánh xạ bảng `access_logs` — nhật ký truy cập dữ liệu cá nhân."""
    __tablename__ = "access_logs"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    actor_id   = Column(Integer)
    actor_role = Column(Text)
    subject_id = Column(Integer)
    action     = Column(Text, nullable=False)
    resource   = Column(Text, nullable=False)
    result     = Column(Text, nullable=False, default="success")
    ip         = Column(Text)
    created_at = Column(Text)

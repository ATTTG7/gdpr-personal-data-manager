"""SQLAlchemy Models cho bảng courses và enrollments."""

from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.database import Base


class Course(Base):
    """Ánh xạ bảng `courses`."""
    __tablename__ = "courses"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    title       = Column(String, nullable=False)
    description = Column(Text)
    instructor  = Column(String)
    price       = Column(Float, nullable=False, default=0.0)
    created_at  = Column(String)

    enrollments = relationship("Enrollment", back_populates="course")


class Enrollment(Base):
    """Ánh xạ bảng `enrollments`."""
    __tablename__ = "enrollments"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id   = Column(Integer, ForeignKey("courses.id"), nullable=False)
    enrolled_at = Column(String)

    __table_args__ = (UniqueConstraint("user_id", "course_id"),)

    user   = relationship("User")
    course = relationship("Course", back_populates="enrollments")

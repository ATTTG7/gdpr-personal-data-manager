"""
Kết nối cơ sở dữ liệu SQLite thông qua SQLAlchemy.

Các thành phần:
- engine      : đối tượng kết nối tới file learnhub.db
- SessionLocal: factory tạo ra từng phiên làm việc với DB
- Base        : lớp cha để định nghĩa các Model (bảng)
- get_db()    : FastAPI dependency — tự động mở/đóng session mỗi request
"""

import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv

# Đọc biến môi trường từ file .env ở thư mục gốc dự án
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env"))

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./learnhub.db")

# connect_args={"check_same_thread": False} là bắt buộc với SQLite
# vì FastAPI xử lý nhiều request đồng thời trên nhiều thread khác nhau
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# Bật FOREIGN KEY enforcement cho SQLite (mặc định SQLite tắt tính năng này)
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# autocommit=False  → phải gọi session.commit() thủ công
# autoflush=False   → không tự đẩy thay đổi vào DB trước khi commit
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Lớp cha cho tất cả các Model SQLAlchemy trong dự án."""
    pass


def get_db():
    """
    FastAPI Dependency — dùng trong Depends(get_db).

    Mỗi HTTP request sẽ nhận một session DB riêng.
    Session tự động đóng sau khi request kết thúc (dù thành công hay lỗi).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

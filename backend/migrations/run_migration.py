"""
Script chạy migration: đọc file SQL và thực thi vào SQLite.

Cách dùng (từ thư mục backend/):
    python migrations/run_migration.py
"""

import os
import sqlite3
from dotenv import load_dotenv

# Đọc DATABASE_URL từ .env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))
db_url = os.getenv("DATABASE_URL", "sqlite:///./learnhub.db")

# Lấy đường dẫn file .db từ DATABASE_URL (bỏ prefix "sqlite:///")
db_path = db_url.replace("sqlite:///", "").replace("sqlite://", "")
if db_path.startswith("./"):
    db_path = os.path.join(os.path.dirname(__file__), "..", db_path[2:])

db_path = os.path.abspath(db_path)
sql_path = os.path.join(os.path.dirname(__file__), "001_init.sql")

print(f"Database: {db_path}")
print(f"Migration: {sql_path}")

conn = sqlite3.connect(db_path)
conn.execute("PRAGMA foreign_keys = ON")

with open(sql_path, "r", encoding="utf-8") as f:
    sql = f.read()

conn.executescript(sql)
conn.commit()
conn.close()

print("✅ Migration 001_init.sql chạy thành công!")

# Hiển thị danh sách bảng đã tạo
conn2 = sqlite3.connect(db_path)
tables = conn2.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
conn2.close()
print(f"Các bảng đã tạo: {[t[0] for t in tables]}")

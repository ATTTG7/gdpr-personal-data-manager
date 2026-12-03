"""
Seed data cho LearnHub — tạo dữ liệu giả lập để test.

Cách chạy (từ thư mục backend/):
    python seeds/seed.py

Dữ liệu tạo ra:
  - 3 users: 1 dpo, 1 support, 1 user thường
  - 3 profiles với trường mã hóa (phone, date_of_birth, address)
  - 3 courses
  - 2 enrollments
  - 2 invoices
  - 3 access_logs mẫu

CẢNH BÁO: Script này XÓA toàn bộ dữ liệu cũ trước khi tạo mới.
           Chỉ dùng cho môi trường development.
"""

import os
import sys
import sqlite3
from pathlib import Path

# Thêm thư mục backend vào sys.path để import được app.*
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from app.security.crypto import encrypt_field
from app.security.auth import hash_password

# Đọc .env
load_dotenv(dotenv_path=Path(__file__).parent.parent.parent / ".env")

# Lấy đường dẫn DB
db_url = os.getenv("DATABASE_URL", "sqlite:///./learnhub.db")
db_path = db_url.replace("sqlite:///", "")
if db_path.startswith("./"):
    db_path = Path(__file__).parent.parent / db_path[2:]
db_path = Path(db_path).resolve()

print(f"Đang kết nối tới: {db_path}")

conn = sqlite3.connect(db_path)
conn.execute("PRAGMA foreign_keys = ON")
cur = conn.cursor()

# ------------------------------------------------------------------
# Xóa dữ liệu cũ (theo thứ tự ngược để tránh lỗi foreign key)
# ------------------------------------------------------------------
print("Đang xóa dữ liệu cũ...")
for table in ["access_logs", "erasure_requests", "invoices",
              "enrollments", "profiles", "courses", "users"]:
    cur.execute(f"DELETE FROM {table}")
    cur.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")

# ------------------------------------------------------------------
# 1. USERS — 3 tài khoản với 3 vai trò khác nhau
# ------------------------------------------------------------------
print("Tạo users...")

# Mật khẩu đơn giản cho môi trường test
# hash_password() dùng bcrypt từ auth.py của A
users = [
    # (email, password, role)
    ("dpo@learnhub.vn",     "Dpo@123456",     "dpo"),
    ("support@learnhub.vn", "Support@123456", "support"),
    ("alice@learnhub.vn",   "Alice@123456",   "user"),
]

user_ids = {}
for email, password, role in users:
    hashed = hash_password(password)
    cur.execute(
        "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
        (email, hashed, role)
    )
    user_id = cur.lastrowid
    user_ids[email] = user_id
    print(f"  ✅ {role}: {email} (id={user_id})")

# ------------------------------------------------------------------
# 2. PROFILES — thông tin cá nhân, các trường nhạy cảm MÃ HÓA
# ------------------------------------------------------------------
print("Tạo profiles (có mã hóa trường nhạy cảm)...")

# encrypt_field() dùng AES-256-GCM từ crypto.py của A
# Trường phone, date_of_birth, address phải mã hóa trước khi lưu
profiles = [
    {
        "user_email":    "dpo@learnhub.vn",
        "full_name":     "Trần Thị DPO",
        "phone":         "0901111111",    # sẽ bị mã hóa
        "date_of_birth": "1985-03-15",   # sẽ bị mã hóa
        "address":       "Hà Nội",        # sẽ bị mã hóa
    },
    {
        "user_email":    "support@learnhub.vn",
        "full_name":     "Nguyễn Văn Support",
        "phone":         "0902222222",
        "date_of_birth": "1990-07-20",
        "address":       "TP. Hồ Chí Minh",
    },
    {
        "user_email":    "alice@learnhub.vn",
        "full_name":     "Lê Thị Alice",
        "phone":         "0903333333",
        "date_of_birth": "2000-01-10",
        "address":       "Số 1 Đại Cồ Việt, Hà Nội",
    },
]

for p in profiles:
    uid = user_ids[p["user_email"]]
    # Mã hóa 3 trường nhạy cảm
    enc_phone = encrypt_field(p["phone"])
    enc_dob   = encrypt_field(p["date_of_birth"])
    enc_addr  = encrypt_field(p["address"])

    cur.execute(
        """INSERT INTO profiles (user_id, full_name, phone, date_of_birth, address)
           VALUES (?, ?, ?, ?, ?)""",
        (uid, p["full_name"], enc_phone, enc_dob, enc_addr)
    )
    print(f"  ✅ Profile: {p['full_name']} (phone mã hóa: {enc_phone[:20]}...)")

# ------------------------------------------------------------------
# 3. COURSES — 3 khóa học mẫu
# ------------------------------------------------------------------
print("Tạo courses...")

courses = [
    ("Python Cơ Bản",         "Học Python từ đầu",         "GV. Minh Tuấn", 500000),
    ("An Toàn Thông Tin",     "Mã hóa, bảo mật mạng",      "GV. Hà Linh",   800000),
    ("Lập Trình Web FastAPI", "Xây dựng REST API Python",  "GV. Đức Anh",   650000),
]

course_ids = []
for title, desc, instructor, price in courses:
    cur.execute(
        "INSERT INTO courses (title, description, instructor, price) VALUES (?, ?, ?, ?)",
        (title, desc, instructor, price)
    )
    course_ids.append(cur.lastrowid)
    print(f"  ✅ Course: {title} (id={cur.lastrowid})")

# ------------------------------------------------------------------
# 4. ENROLLMENTS — alice đăng ký 2 khóa học
# ------------------------------------------------------------------
print("Tạo enrollments...")

alice_id = user_ids["alice@learnhub.vn"]
for course_id in course_ids[:2]:
    cur.execute(
        "INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)",
        (alice_id, course_id)
    )
    print(f"  ✅ Alice đăng ký course_id={course_id}")

# Lấy enrollment_ids vừa tạo
cur.execute("SELECT id FROM enrollments WHERE user_id=?", (alice_id,))
enrollment_ids = [row[0] for row in cur.fetchall()]

# ------------------------------------------------------------------
# 5. INVOICES — hóa đơn cho 2 enrollment của alice
# ------------------------------------------------------------------
print("Tạo invoices (billing_address mã hóa)...")

for i, (eid, (title, _, _, price)) in enumerate(zip(enrollment_ids, courses[:2])):
    enc_billing = encrypt_field("Số 1 Đại Cồ Việt, Hà Nội")
    cur.execute(
        """INSERT INTO invoices (user_id, enrollment_id, amount, billing_address)
           VALUES (?, ?, ?, ?)""",
        (alice_id, eid, price, enc_billing)
    )
    print(f"  ✅ Invoice: {title} = {price:,} VNĐ")

# ------------------------------------------------------------------
# 6. ACCESS_LOGS — nhật ký mẫu
# ------------------------------------------------------------------
print("Tạo access_logs mẫu...")

dpo_id     = user_ids["dpo@learnhub.vn"]
support_id = user_ids["support@learnhub.vn"]

logs = [
    (alice_id,   "user",    alice_id,   "view",   "profiles", "success", "127.0.0.1"),
    (support_id, "support", alice_id,   "view",   "profiles", "success", "192.168.1.10"),
    (alice_id,   "user",    alice_id,   "export", "profiles", "success", "127.0.0.1"),
]

for actor_id, actor_role, subject_id, action, resource, result, ip in logs:
    cur.execute(
        """INSERT INTO access_logs (actor_id, actor_role, subject_id, action, resource, result, ip)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (actor_id, actor_role, subject_id, action, resource, result, ip)
    )
print(f"  ✅ {len(logs)} access_logs")

# ------------------------------------------------------------------
# Lưu và đóng
# ------------------------------------------------------------------
conn.commit()
conn.close()

print("\n🎉 Seed hoàn thành!")
print("\nTài khoản test:")
print("  DPO     : dpo@learnhub.vn     / Dpo@123456")
print("  Support : support@learnhub.vn / Support@123456")
print("  User    : alice@learnhub.vn   / Alice@123456")

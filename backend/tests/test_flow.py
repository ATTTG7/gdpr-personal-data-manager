"""
Script test thủ công luồng đăng nhập → lấy token → gọi /me/data.
Chạy: python tests/test_flow.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import uvicorn, threading, time, httpx

def run_server():
    uvicorn.run("app.main:app", host="127.0.0.1", port=8004, log_level="error")

t = threading.Thread(target=run_server, daemon=True)
t.start()
time.sleep(3)

BASE = "http://127.0.0.1:8004/api/v1"

# ---- Test 1: đăng nhập thành công ----
print("=== Test 1: Đăng nhập alice ===")
r = httpx.post(f"{BASE}/auth/login", json={"email": "alice@learnhub.vn", "password": "Alice@123456"})
print(f"Status : {r.status_code}")
data  = r.json()
token = data.get("access_token", "")
print(f"Role   : {data.get('role')}")
print(f"Token  : {token[:30]}...")

# ---- Test 2: GET /me/data với token ----
print()
print("=== Test 2: GET /me/data (có token) ===")
headers = {"Authorization": f"Bearer {token}"}
r2 = httpx.get(f"{BASE}/me/data", headers=headers)
print(f"Status : {r2.status_code}")
body = r2.json()
print(f"Email  : {body['user']['email']}")
print(f"Tên    : {body['profile']['full_name']}")
print(f"Phone  : {body['profile']['phone']}")    # phải là 0903333333 (đã giải mã)
print(f"Địa chỉ: {body['profile']['address']}")

# ---- Test 3: không có token → 401 ----
print()
print("=== Test 3: GET /me/data (không có token) ===")
r3 = httpx.get(f"{BASE}/me/data")
print(f"Status : {r3.status_code}  ← mong đợi 401")

# ---- Test 4: sai mật khẩu → 401 ----
print()
print("=== Test 4: Đăng nhập sai mật khẩu ===")
r4 = httpx.post(f"{BASE}/auth/login", json={"email": "alice@learnhub.vn", "password": "SaiMatKhau"})
print(f"Status : {r4.status_code}  ← mong đợi 401")
print(f"Message: {r4.json().get('error', {}).get('message', '')}")

# ---- Test 5: PATCH /me/data sửa số điện thoại ----
print()
print("=== Test 5: PATCH /me/data (sửa phone) ===")
r5 = httpx.patch(f"{BASE}/me/data", headers=headers, json={"phone": "0999888777"})
print(f"Status : {r5.status_code}")
new_phone = r5.json()["profile"]["phone"]
print(f"Phone mới: {new_phone}  ← phải là 0999888777")

print()
print("=== Tất cả test chạy xong ===")

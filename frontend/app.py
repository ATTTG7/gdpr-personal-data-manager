"""Giao diện LearnHub GDPR (Streamlit) – Owner: C.

Chạy:  streamlit run app.py
Biến môi trường:  API_BASE_URL (mặc định http://127.0.0.1:8000)

Đường dẫn endpoint khớp với docs/api/openapi.json (LearnHub API v1.0.0).
"""

import json
import os

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT = 10

PURPOSES = [
    "Tạo và quản lý tài khoản (hợp đồng)",
    "Ghi nhận tiến độ học tập (hợp đồng)",
    "Thanh toán và hóa đơn (hợp đồng, nghĩa vụ pháp lý)",
    "Bảo mật và phòng gian lận (lợi ích chính đáng)",
    "Gửi bản tin/khuyến mãi (sự đồng ý)",
    "Xử lý yêu cầu quyền của chủ thể dữ liệu (nghĩa vụ pháp lý)",
]


def api(method, path, **kwargs):
    """Gọi API, trả về (ok, dữ liệu hoặc thông báo lỗi)."""
    headers = {}
    token = st.session_state.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = requests.request(
            method, f"{API_BASE_URL}/api/v1{path}", headers=headers, timeout=TIMEOUT, **kwargs
        )
    except requests.RequestException as exc:
        return False, f"Không kết nối được API: {exc}"
    if resp.status_code == 401:
        return False, "Chưa đăng nhập hoặc phiên đã hết hạn (401)."
    if resp.status_code == 403:
        return False, "Bạn không có quyền thực hiện thao tác này (403)."
    if resp.status_code == 422:
        return False, f"Dữ liệu không hợp lệ (422): {resp.text}"
    if resp.status_code >= 400:
        return False, f"Lỗi {resp.status_code}: {resp.text}"
    if resp.headers.get("content-type", "").startswith("application/json"):
        return True, resp.json()
    return True, resp.content


def page_login():
    st.header("Đăng nhập")
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Mật khẩu", type="password")
        submitted = st.form_submit_button("Đăng nhập")
    if submitted:
        ok, data = api("POST", "/auth/login", json={"email": email, "password": password})
        if ok:
            st.session_state.token = data["access_token"]
            st.session_state.role = data.get("role", "user")
            st.rerun()
        else:
            st.error(data)


def page_view():
    st.header("Dữ liệu cá nhân của tôi")
    ok, data = api("GET", "/me/data")
    if not ok:
        st.error(data)
        return
    st.subheader("Tài khoản")
    st.json(data["user"])
    st.subheader("Hồ sơ")
    if data.get("profile"):
        st.json(data["profile"])
    else:
        st.info("Chưa có hồ sơ.")


def page_edit():
    st.header("Sửa dữ liệu cá nhân")
    ok, data = api("GET", "/me/data")
    if not ok:
        st.error(data)
        return
    profile = data.get("profile") or {}
    with st.form("edit"):
        full_name = st.text_input("Họ tên", value=profile.get("full_name") or "")
        phone = st.text_input("Số điện thoại", value=profile.get("phone") or "")
        dob = st.text_input("Ngày sinh (YYYY-MM-DD)", value=profile.get("date_of_birth") or "")
        address = st.text_input("Địa chỉ", value=profile.get("address") or "")
        submitted = st.form_submit_button("Lưu")
    if submitted:
        # Chỉ gửi các trường đã nhập, đúng với ProfileUpdate (mọi trường optional).
        payload = {
            "full_name": full_name or None,
            "phone": phone or None,
            "date_of_birth": dob or None,
            "address": address or None,
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        ok, result = api("PATCH", "/me/data", json=payload)
        if ok:
            st.success("Đã lưu.")
        else:
            st.error(result)


def page_export():
    st.header("Xuất dữ liệu cá nhân (GDPR Điều 20)")
    st.caption("API hiện chỉ xuất JSON.")
    ok, content = api("GET", "/me/export")
    if ok:
        st.download_button(
            "Tải về my-data.json",
            data=json.dumps(content, ensure_ascii=False, indent=2) if isinstance(content, dict) else content,
            file_name="my-data.json",
            mime="application/json",
        )
    else:
        st.error(content)


def page_erasure():
    st.header("Yêu cầu xóa dữ liệu (GDPR Điều 17)")
    with st.form("erasure"):
        reason = st.text_area("Lý do (không bắt buộc)")
        confirmed = st.checkbox("Tôi hiểu một số dữ liệu có thể được giữ lại theo nghĩa vụ pháp lý.")
        submitted = st.form_submit_button("Gửi yêu cầu")
    if submitted:
        if not confirmed:
            st.warning("Vui lòng xác nhận trước khi gửi.")
        else:
            ok, result = api("POST", "/me/erasure", json={"reason": reason or None})
            if ok:
                st.success(f"Đã gửi yêu cầu #{result.get('id')} – trạng thái: {result.get('status')}")
            else:
                st.error(result)

    st.subheader("Các yêu cầu của tôi")
    ok, items = api("GET", "/me/erasure")
    if ok:
        for item in items:
            st.write(
                f"- #{item.get('id')} – **{item.get('status')}** – "
                f"gửi lúc {item.get('requested_at') or '?'}"
            )
    else:
        st.error(items)


def page_privacy():
    st.header("Thông báo quyền riêng tư")
    st.write("Nội dung này phải khớp với docs/02-ropa.md (RoPA).")
    for purpose in PURPOSES:
        st.markdown(f"- {purpose}")


def page_dpo_erasure():
    st.header("DPO – Duyệt yêu cầu xóa")
    ok, items = api("GET", "/admin/erasure")
    if not ok:
        st.error(items)
        return
    if not items:
        st.info("Không có yêu cầu nào.")
    for item in items:
        rid = item.get("id")
        cols = st.columns([4, 1, 1])
        cols[0].write(f"#{rid} – user {item.get('user_id')} – **{item.get('status')}** – {item.get('reason') or ''}")
        if cols[1].button("Duyệt", key=f"approve-{rid}"):
            ok2, res = api("PATCH", f"/admin/erasure/{rid}", json={"decision": "approve"})
            st.success(f"Đã duyệt, trạng thái: {res.get('status')}") if ok2 else st.error(res)
        if cols[2].button("Từ chối", key=f"reject-{rid}"):
            ok2, res = api("PATCH", f"/admin/erasure/{rid}", json={"decision": "reject"})
            st.success(f"Đã từ chối, trạng thái: {res.get('status')}") if ok2 else st.error(res)


def page_retention():
    st.header("DPO – Retention job")
    st.caption("dry_run=true chỉ đếm, không xóa. Chạy thật phải xác nhận trước.")
    if st.button("Chạy thử (dry run)"):
        ok, res = api("POST", "/admin/retention/run", params={"dry_run": "true"})
        st.json(res) if ok else st.error(res)
    confirm = st.checkbox("Tôi xác nhận xóa thật dữ liệu hết hạn")
    if st.button("Chạy thật", disabled=not confirm):
        ok, res = api("POST", "/admin/retention/run", params={"dry_run": "false"})
        st.json(res) if ok else st.error(res)


def main():
    st.set_page_config(page_title="LearnHub GDPR", layout="wide")

    if not st.session_state.get("token"):
        page_login()
        page_privacy()
        return

    role = st.session_state.get("role", "user")
    pages = {
        "Xem dữ liệu": page_view,
        "Sửa dữ liệu": page_edit,
        "Xuất dữ liệu": page_export,
        "Yêu cầu xóa": page_erasure,
        "Quyền riêng tư": page_privacy,
    }
    if role == "dpo":
        pages["DPO – Duyệt xóa"] = page_dpo_erasure
        pages["DPO – Retention"] = page_retention

    with st.sidebar:
        st.write(f"Vai trò: **{role}**")
        choice = st.radio("Chức năng", list(pages.keys()))
        if st.button("Đăng xuất"):
            st.session_state.clear()
            st.rerun()
    pages[choice]()


if __name__ == "__main__":
    main()

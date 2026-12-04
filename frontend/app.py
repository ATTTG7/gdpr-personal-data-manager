"""Giao diện LearnHub – Cổng quản lý tài khoản và dữ liệu cá nhân."""

import json
import os

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TIMEOUT = 10

PRIVACY_PURPOSES = [
    ("Quản lý tài khoản & dịch vụ học", "Thực hiện hợp đồng", "Trong thời gian hoạt động và 30 ngày sau khi đóng"),
    ("Ghi nhận đăng ký khóa học", "Thực hiện hợp đồng", "Cùng vòng đời tài khoản"),
    ("Thanh toán & lưu trữ hóa đơn", "Thực hiện hợp đồng & nghĩa vụ pháp lý", "7 năm kể từ ngày phát hành"),
    ("Bảo mật & nhật ký truy cập", "Lợi ích chính đáng", "12 tháng"),
    ("Gửi bản tin & khuyến mãi", "Sự đồng ý của bạn", "Đến khi rút đồng ý hoặc 24 tháng không tương tác"),
    ("Xử lý yêu cầu quyền dữ liệu", "Nghĩa vụ pháp lý", "3 năm kể từ ngày hoàn tất"),
]

STATUS_META = {
    "active": ("Đang hoạt động", "green", ":material/check_circle:"),
    "closed": ("Đã đóng", "orange", ":material/pause_circle:"),
    "deleted": ("Đã xóa", "red", ":material/cancel:"),
    "anonymized": ("Đã ẩn danh", "red", ":material/visibility_off:"),
    "pending": ("Đang chờ xử lý", "orange", ":material/schedule:"),
    "approved": ("Đã duyệt", "blue", ":material/thumb_up:"),
    "completed": ("Đã hoàn tất", "green", ":material/task_alt:"),
    "rejected": ("Đã từ chối", "red", ":material/block:"),
}

ROLE_META = {
    "user": ("Thành viên", "blue", ":material/person:"),
    "support": ("Hỗ trợ khách hàng", "violet", ":material/support_agent:"),
    "dpo": ("Quản trị bảo mật (DPO)", "primary", ":material/admin_panel_settings:"),
}


def _fmt_dt(val):
    if not val:
        return "—"
    s = str(val).replace("T", " ")
    if "+" in s:
        s = s.split("+", 1)[0]
    if "." in s:
        s = s.split(".", 1)[0]
    return s


def _fmt_money(amount):
    if amount is None:
        return "—"
    try:
        return f"{float(amount):,.0f} VNĐ"
    except (TypeError, ValueError):
        return str(amount)


def _status_text(code):
    return STATUS_META.get(code, (code or "—", "gray", None))[0]


def _render_status_badge(code):
    label, color, icon = STATUS_META.get(code, (code or "—", "gray", ":material/info:"))
    st.badge(label, icon=icon, color=color)


def _render_role_badge(role):
    label, color, icon = ROLE_META.get(role, (role or "—", "gray", ":material/person:"))
    st.badge(label, icon=icon, color=color)


def api(method, path, **kwargs):
    headers = {}
    token = st.session_state.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = requests.request(
            method, f"{API_BASE_URL}/api/v1{path}", headers=headers, timeout=TIMEOUT, **kwargs
        )
    except requests.RequestException:
        return False, "Không thể kết nối tới máy chủ. Vui lòng thử lại sau."
    if resp.status_code == 401:
        return False, "Email hoặc mật khẩu không đúng, hoặc phiên đăng nhập đã hết hạn."
    if resp.status_code == 403:
        return False, "Bạn không có quyền thực hiện thao tác này."
    if resp.status_code == 422:
        try:
            detail = resp.json().get("detail", resp.text)
            if isinstance(detail, list) and detail:
                msgs = "; ".join(str(err.get("msg", err)) for err in detail)
                return False, f"Thông tin chưa hợp lệ: {msgs}"
        except Exception:
            pass
        return False, "Thông tin gửi lên chưa hợp lệ."
    if resp.status_code >= 400:
        try:
            err = resp.json().get("error", {})
            if isinstance(err, dict) and err.get("message"):
                return False, err["message"]
        except Exception:
            pass
        return False, f"Đã xảy ra lỗi ({resp.status_code})."
    if resp.headers.get("content-type", "").startswith("application/json"):
        return True, resp.json()
    return True, resp.content


def _render_privacy_table():
    rows = [
        {"Mục đích": name, "Cơ sở pháp lý": basis, "Thời hạn lưu trữ": ret}
        for name, basis, ret in PRIVACY_PURPOSES
    ]
    st.dataframe(rows, width="stretch", hide_index=True)


@st.dialog("Chính sách quyền riêng tư", width="large")
def _privacy_dialog():
    st.caption("Chúng tôi chỉ thu thập dữ liệu cần thiết để cung cấp dịch vụ học tập và tuân thủ quy định pháp luật.")
    _render_privacy_table()


def page_login():
    st.write("")
    st.write("")
    _, center, _ = st.columns([1.15, 1.2, 1.15])

    with center:
        st.markdown("## :material/school: LearnHub")
        st.caption("Đăng nhập để truy cập tài khoản và quản lý dữ liệu cá nhân.")

        with st.container(border=True):
            with st.form("login"):
                email = st.text_input("Email", placeholder="name@example.com")
                password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu")
                submitted = st.form_submit_button(
                    "Đăng nhập",
                    icon=":material/login:",
                    width="stretch",
                    type="primary",
                )

            if submitted:
                ok, data = api("POST", "/auth/login", json={"email": email.strip(), "password": password})
                if ok:
                    st.session_state.token = data["access_token"]
                    st.session_state.role = data.get("role", "user")
                    st.session_state.email = email.strip()
                    st.toast("Đăng nhập thành công!", icon=":material/check_circle:")
                    st.rerun()
                else:
                    st.error(data, icon=":material/error:")

        if st.button("Chính sách quyền riêng tư", icon=":material/policy:", width="stretch"):
            _privacy_dialog()


def _field_row(label, value):
    c1, c2 = st.columns([1, 1.6])
    c1.markdown(f":gray[**{label}**]")
    c2.write(value if value not in (None, "") else "—")


def _stat_card(icon, label, value_md):
    with st.container(border=True):
        st.caption(f"{icon} {label}")
        st.markdown(f"**{value_md}**")


def page_view():
    ok, data = api("GET", "/me/data")
    if not ok:
        st.error(data, icon=":material/error:")
        return

    user_info = data.get("user") or {}
    profile = data.get("profile") or {}
    purposes = data.get("purposes") or {}

    acc_sec = purposes.get("account") or {}
    acc_data = acc_sec.get("data") if isinstance(acc_sec.get("data"), dict) else {}
    learn_sec = purposes.get("learning") or {}
    learn_data = learn_sec.get("data") if isinstance(learn_sec.get("data"), list) else []
    inv_sec = purposes.get("invoices") or {}
    inv_data = inv_sec.get("data") if isinstance(inv_sec.get("data"), list) else []
    con_sec = purposes.get("consents") or {}
    con_data = con_sec.get("data") if isinstance(con_sec.get("data"), dict) else {}

    full_name = profile.get("full_name") or acc_data.get("full_name") or "Chưa cập nhật"
    marketing_on = bool(con_data.get("marketing", False))

    st.header(f"Xin chào, {full_name}")
    with st.container(horizontal=True, vertical_alignment="center"):
        _render_status_badge(user_info.get("status"))
        _render_role_badge(user_info.get("role"))
        st.caption(f"Email: {user_info.get('email', '—')}")

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        _stat_card(":material/person:", "Họ và tên", full_name)
    with m2:
        _stat_card(":material/school:", "Khóa học đã đăng ký", f":blue[{len(learn_data)} khóa học]")
    with m3:
        _stat_card(":material/receipt_long:", "Hóa đơn thanh toán", f":blue[{len(inv_data)} hóa đơn]")
    with m4:
        _stat_card(
            ":material/mark_email_read:",
            "Bản tin email",
            ":green[Đang bật]" if marketing_on else ":gray[Đã tắt]",
        )

    tab_profile, tab_courses, tab_invoices, tab_consent = st.tabs([
        ":material/badge: Tài khoản & Hồ sơ",
        ":material/menu_book: Khóa học",
        ":material/receipt: Hóa đơn",
        ":material/notifications: Bản tin & Đồng ý",
    ])

    with tab_profile:
        c_left, c_right = st.columns(2, gap="medium")
        with c_left:
            with st.container(border=True):
                st.subheader(":material/account_circle: Tài khoản")
                _field_row("Email", user_info.get("email"))
                _field_row("Loại tài khoản", ROLE_META.get(user_info.get("role"), (user_info.get("role"),))[0])
                _field_row("Trạng thái", _status_text(user_info.get("status")))
                _field_row("Ngày tham gia", _fmt_dt(user_info.get("created_at")))
        with c_right:
            with st.container(border=True):
                st.subheader(":material/contact_mail: Thông tin liên hệ")
                if profile or acc_data:
                    _field_row("Họ và tên", full_name)
                    _field_row("Số điện thoại", profile.get("phone") or acc_data.get("phone"))
                    _field_row("Ngày sinh", profile.get("date_of_birth") or acc_data.get("date_of_birth"))
                    _field_row("Địa chỉ", profile.get("address") or acc_data.get("address"))
                    _field_row("Cập nhật gần nhất", _fmt_dt(profile.get("updated_at")))
                else:
                    st.info("Chưa có thông tin hồ sơ.", icon=":material/info:")

    with tab_courses:
        if learn_data:
            rows = [
                {
                    "Mã khóa học": item.get("course_id"),
                    "Tên khóa học": item.get("course_title"),
                    "Ngày đăng ký": _fmt_dt(item.get("enrolled_at")),
                }
                for item in learn_data
            ]
            st.dataframe(rows, width="stretch", hide_index=True)
        else:
            st.info("Bạn chưa đăng ký khóa học nào.", icon=":material/info:")

    with tab_invoices:
        if inv_data:
            rows = [
                {
                    "Mã hóa đơn": f"#{inv.get('id')}",
                    "Số tiền": inv.get("amount"),
                    "Địa chỉ thanh toán": inv.get("billing_address") or "—",
                    "Ngày phát hành": _fmt_dt(inv.get("issued_at")),
                    "Lưu trữ đến": _fmt_dt(inv.get("retain_until")),
                }
                for inv in inv_data
            ]
            st.dataframe(
                rows,
                width="stretch",
                hide_index=True,
                column_config={
                    "Số tiền": st.column_config.NumberColumn("Số tiền", format="%,.0f VNĐ"),
                },
            )
        else:
            st.info("Chưa có hóa đơn thanh toán nào.", icon=":material/info:")

    with tab_consent:
        with st.container(border=True):
            if marketing_on:
                st.success("Bạn đang đăng ký nhận bản tin khóa học và ưu đãi qua email.", icon=":material/check_circle:")
            else:
                st.info("Bạn hiện không nhận bản tin tiếp thị qua email.", icon=":material/notifications_off:")
            _field_row("Thời điểm đồng ý", _fmt_dt(con_data.get("granted_at")))
            _field_row("Thời điểm hủy đăng ký", _fmt_dt(con_data.get("withdrawn_at")))
            st.caption("Bạn có thể thay đổi tùy chọn này bất kỳ lúc nào tại mục Chỉnh sửa hồ sơ.")


def page_edit():
    st.header(":material/edit: Chỉnh sửa hồ sơ")

    ok, data = api("GET", "/me/data")
    if not ok:
        st.error(data, icon=":material/error:")
        return

    user_info = data.get("user") or {}
    profile = data.get("profile") or {}
    consent_cur = bool(
        ((data.get("purposes") or {}).get("consents") or {}).get("data", {}).get("marketing", False)
    )

    with st.container(border=True):
        st.caption(f"Email tài khoản: **{user_info.get('email', '—')}**")
        with st.form("edit"):
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Họ và tên", value=profile.get("full_name") or "")
            phone = c2.text_input("Số điện thoại", value=profile.get("phone") or "", placeholder="+44 7700 900103")
            dob = c1.text_input("Ngày sinh (YYYY-MM-DD)", value=profile.get("date_of_birth") or "", placeholder="2000-01-10")
            address = c2.text_input("Địa chỉ", value=profile.get("address") or "")
            marketing = st.checkbox("Nhận bản tin khóa học và ưu đãi qua email", value=consent_cur)
            submitted = st.form_submit_button("Lưu thay đổi", icon=":material/save:", type="primary")

        if submitted:
            payload = {
                "full_name": full_name.strip() or None,
                "phone": phone.strip() or None,
                "date_of_birth": dob.strip() or None,
                "address": address.strip() or None,
            }
            payload = {k: v for k, v in payload.items() if v is not None}
            payload["marketing_consent"] = marketing
            ok_save, result = api("PATCH", "/me/data", json=payload)
            if ok_save:
                st.toast("Đã cập nhật thông tin cá nhân!", icon=":material/check_circle:")
                st.success("Đã cập nhật thông tin cá nhân.", icon=":material/check_circle:")
            else:
                st.error(result, icon=":material/error:")


def page_export():
    st.header(":material/download: Xuất dữ liệu cá nhân")
    st.caption("Tải về bản sao toàn bộ dữ liệu cá nhân của bạn trên LearnHub.")

    with st.container(border=True):
        fmt_choice = st.segmented_control(
            "Chọn định dạng tệp",
            options=["JSON", "CSV"],
            default="JSON",
            selection_mode="single",
            required=True,
        )
        fmt = (fmt_choice or "JSON").lower()

        ok, content = api("GET", "/me/export", params={"format": fmt})
        if not ok:
            st.error(content, icon=":material/error:")
            return

        if fmt == "json":
            pretty_json = json.dumps(content, ensure_ascii=False, indent=2) if isinstance(content, dict) else content
            st.download_button(
                "Tải xuống my-data.json",
                data=pretty_json,
                file_name="my-data.json",
                mime="application/json",
                icon=":material/download:",
                type="primary",
            )
        else:
            st.download_button(
                "Tải xuống my-data.csv",
                data=content,
                file_name="my-data.csv",
                mime="text/csv",
                icon=":material/download:",
                type="primary",
            )


def page_erasure():
    st.header(":material/delete_forever: Xóa tài khoản & Dữ liệu cá nhân")

    col_form, col_list = st.columns([1, 1.3], gap="large")

    with col_form:
        with st.container(border=True):
            st.subheader("Gửi yêu cầu xóa")
            st.info(
                "Sau khi được phê duyệt, thông tin hồ sơ và lịch sử học tập của bạn sẽ bị xóa. "
                "Hóa đơn còn thời hạn lưu trữ kế toán sẽ được giữ lại ở dạng ẩn danh. "
                "Thời hạn xử lý tối đa 30 ngày.",
                icon=":material/info:",
            )
            with st.form("erasure"):
                reason = st.text_area("Lý do (không bắt buộc)", placeholder="Nhập lý do nếu muốn...")
                confirmed = st.checkbox("Tôi hiểu và xác nhận muốn xóa tài khoản.")
                submitted = st.form_submit_button("Gửi yêu cầu", icon=":material/send:", type="primary")
            if submitted:
                if not confirmed:
                    st.warning("Vui lòng đánh dấu xác nhận trước khi gửi.", icon=":material/warning:")
                else:
                    ok, result = api("POST", "/me/erasure", json={"reason": reason or None})
                    if ok:
                        st.toast(f"Đã tiếp nhận yêu cầu #{result.get('id')}", icon=":material/check_circle:")
                        st.rerun()
                    else:
                        st.error(result, icon=":material/error:")

    with col_list:
        with st.container(border=True):
            st.subheader("Yêu cầu đã gửi")
            ok, items = api("GET", "/me/erasure")
            if not ok:
                st.error(items, icon=":material/error:")
                return
            if not items:
                st.info("Chưa có yêu cầu nào.", icon=":material/inbox:")
                return
            rows = [
                {
                    "Mã": f"#{item.get('id')}",
                    "Trạng thái": _status_text(item.get("status")),
                    "Ngày gửi": _fmt_dt(item.get("requested_at")),
                    "Hạn xử lý": _fmt_dt(item.get("due_at")),
                    "Lý do": item.get("reason") or "—",
                    "Phản hồi": item.get("notes") or "—",
                }
                for item in items
            ]
            st.dataframe(rows, width="stretch", hide_index=True)


def page_privacy():
    st.header(":material/policy: Chính sách quyền riêng tư")
    st.caption("Thông tin về mục đích xử lý, cơ sở pháp lý và thời hạn lưu trữ dữ liệu tại LearnHub.")
    with st.container(border=True):
        _render_privacy_table()


def page_dpo_erasure():
    st.header(":material/fact_check: Duyệt yêu cầu xóa dữ liệu")

    with st.container(horizontal=True, vertical_alignment="center"):
        status_opt = st.segmented_control(
            "Trạng thái",
            options=["pending", "completed", "rejected"],
            default="pending",
            format_func=lambda s: STATUS_META.get(s, (s,))[0],
            selection_mode="single",
            required=True,
        )
        only_overdue = st.toggle("Chỉ xem quá hạn (30 ngày)", value=False)

    params = {"overdue": "true"} if only_overdue else {"status": status_opt or "pending"}
    ok, items = api("GET", "/admin/erasure", params=params)
    if not ok:
        st.error(items, icon=":material/error:")
        return
    if not items:
        st.info("Không có yêu cầu nào phù hợp.", icon=":material/inbox:")
        return

    for item in items:
        rid = item.get("id")
        with st.container(border=True):
            c_info, c_note, c_act = st.columns([2.2, 1.5, 1.1])
            with c_info:
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.markdown(f"**Yêu cầu #{rid}** · User #{item.get('user_id')}")
                    _render_status_badge(item.get("status"))
                st.caption(
                    f"Lý do: {item.get('reason') or '—'}  \n"
                    f"Gửi: {_fmt_dt(item.get('requested_at'))} · Hạn: {_fmt_dt(item.get('due_at'))}"
                )
            if item.get("status") == "pending":
                note_input = c_note.text_input(
                    "Ghi chú",
                    key=f"note-{rid}",
                    label_visibility="collapsed",
                    placeholder="Ghi chú (bắt buộc khi từ chối)...",
                )
                b1, b2 = c_act.columns(2)
                if b1.button("Duyệt", key=f"approve-{rid}", type="primary", width="stretch"):
                    ok2, res = api("PATCH", f"/admin/erasure/{rid}", json={"decision": "approve", "notes": note_input or None})
                    if ok2:
                        st.toast(f"Đã duyệt #{rid}", icon=":material/check_circle:")
                        st.rerun()
                    else:
                        st.error(res, icon=":material/error:")
                if b2.button("Từ chối", key=f"reject-{rid}", width="stretch"):
                    ok2, res = api("PATCH", f"/admin/erasure/{rid}", json={"decision": "reject", "notes": note_input or None})
                    if ok2:
                        st.toast(f"Đã từ chối #{rid}", icon=":material/block:")
                        st.rerun()
                    else:
                        st.error(res, icon=":material/error:")
            else:
                c_note.write(f"Ghi chú: {item.get('notes') or '—'}")
                if item.get("retained_summary"):
                    with c_act.expander("Chi tiết xử lý"):
                        try:
                            summary = json.loads(item["retained_summary"])
                            st.caption(
                                f"Hóa đơn giữ lại: **{summary.get('invoices_retained', 0)}** · "
                                f"Hóa đơn hết hạn đã xóa: **{summary.get('invoices_expired_deleted', 0)}**"
                            )
                            if summary.get("retained_reason"):
                                st.caption(summary["retained_reason"])
                        except Exception:
                            st.write(item.get("retained_summary"))


def page_dpo_logs():
    st.header(":material/history: Nhật ký truy cập")

    with st.container(border=True):
        col1, col2, col3, col4 = st.columns(4)
        actor_id = col1.text_input("Actor ID")
        subject_id = col2.text_input("Subject ID")
        action = col3.text_input("Hành động", placeholder="view, edit, export...")
        result = col4.selectbox("Kết quả", ["", "success", "denied", "error"])

    params = {}
    if actor_id.strip().isdigit():
        params["actor_id"] = int(actor_id.strip())
    if subject_id.strip().isdigit():
        params["subject_id"] = int(subject_id.strip())
    if action.strip():
        params["action"] = action.strip()
    if result:
        params["result"] = result

    ok, logs = api("GET", "/admin/access-logs", params=params)
    if not ok:
        st.error(logs, icon=":material/error:")
        return
    if not logs:
        st.info("Không có bản ghi nào.", icon=":material/inbox:")
        return
    formatted_logs = [
        {
            "ID": row.get("id"),
            "Actor ID": row.get("actor_id") if row.get("actor_id") is not None else "—",
            "Vai trò": ROLE_META.get(row.get("actor_role"), (row.get("actor_role") or "—",))[0],
            "Subject ID": row.get("subject_id") if row.get("subject_id") is not None else "—",
            "Hành động": row.get("action"),
            "Tài nguyên": row.get("resource"),
            "Kết quả": row.get("result"),
            "IP": row.get("ip") or "—",
            "Thời điểm": _fmt_dt(row.get("created_at")),
        }
        for row in logs
    ]
    st.dataframe(formatted_logs, width="stretch", hide_index=True)


def page_support():
    st.header(":material/support_agent: Tra cứu hồ sơ khách hàng")

    with st.container(border=True):
        col_id, col_btn = st.columns([2, 1], vertical_alignment="bottom")
        uid = col_id.number_input("ID người dùng", min_value=1, step=1, value=3)
        search = col_btn.button("Tra cứu", icon=":material/search:", type="primary", width="stretch")

    if search:
        ok, res = api("GET", f"/support/users/{int(uid)}")
        if ok:
            with st.container(border=True):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.subheader(f"Người dùng #{res.get('id')}")
                    _render_status_badge(res.get("status"))
                _field_row("Email", res.get("email"))
                _field_row("Họ tên", res.get("full_name"))
                _field_row("Số điện thoại", res.get("phone"))
        else:
            st.error(res, icon=":material/error:")


RETENTION_ITEMS = [
    ("closed_accounts_expired", "Tài khoản đã đóng", "Quá 30 ngày kể từ khi đóng", "Xóa hồ sơ & ẩn danh tài khoản", ":material/person_off:"),
    ("stale_marketing_consents", "Đồng ý bản tin", "Không tương tác quá 24 tháng", "Tự động tắt nhận bản tin", ":material/unsubscribe:"),
    ("invoices_expired", "Hóa đơn thanh toán", "Hết hạn lưu trữ (7 năm)", "Xóa chứng từ hết hạn", ":material/receipt_long:"),
    ("access_logs_expired", "Nhật ký truy cập", "Quá 12 tháng", "Xóa bản ghi nhật ký cũ", ":material/history:"),
    ("erasure_requests_expired", "Yêu cầu xóa đã xử lý", "Quá 3 năm kể từ ngày duyệt", "Xóa hồ sơ yêu cầu cũ", ":material/folder_delete:"),
]


def page_retention():
    st.header(":material/cleaning_services: Dọn dẹp dữ liệu hết hạn")
    st.caption("Kiểm tra và xử lý định kỳ các bản ghi đã quá thời hạn lưu trữ theo chính sách.")

    with st.container(border=True):
        c1, c2 = st.columns([1, 1.2], vertical_alignment="bottom")
        with c1:
            run_check = st.button("Kiểm tra dữ liệu quá hạn", icon=":material/search:", width="stretch")
        with c2:
            confirm = st.checkbox("Tôi xác nhận xóa vĩnh viễn các dữ liệu đã quá hạn")
            run_exec = st.button(
                "Thực thi dọn dẹp",
                icon=":material/delete_sweep:",
                disabled=not confirm,
                type="primary",
                width="stretch",
            )

    if run_check:
        ok, res = api("POST", "/admin/retention/run", params={"dry_run": "true"})
        if ok:
            st.session_state["retention_result"] = res
            st.toast("Đã hoàn tất kiểm tra dữ liệu quá hạn.", icon=":material/search:")
        else:
            st.error(res, icon=":material/error:")

    if run_exec:
        ok, res = api("POST", "/admin/retention/run", params={"dry_run": "false"})
        if ok:
            st.session_state["retention_result"] = res
            st.toast("Đã dọn dẹp xong dữ liệu quá hạn!", icon=":material/check_circle:")
        else:
            st.error(res, icon=":material/error:")

    res = st.session_state.get("retention_result")
    if not res:
        st.info("Nhấn **Kiểm tra dữ liệu quá hạn** để xem trước số lượng bản ghi cần xử lý.", icon=":material/info:")
        return

    is_dry = bool(res.get("dry_run", True))
    total = sum(int(res.get(k, 0) or 0) for k, *_ in RETENTION_ITEMS)

    with st.container(horizontal=True, vertical_alignment="center"):
        if is_dry:
            st.badge("Chế độ kiểm tra (chưa xóa)", icon=":material/preview:", color="blue")
        else:
            st.badge("Đã thực thi dọn dẹp", icon=":material/check_circle:", color="green")
        st.caption(f"Thời điểm chạy: {_fmt_dt(res.get('ran_at'))} · Tổng bản ghi: **{total}**")

    if is_dry and total > 0:
        st.warning(f"Phát hiện **{total}** bản ghi đã quá thời hạn lưu trữ, sẵn sàng để dọn dẹp.", icon=":material/warning:")
    elif is_dry and total == 0:
        st.success("Không có bản ghi nào quá thời hạn lưu trữ.", icon=":material/check_circle:")
    else:
        st.success(f"Đã xử lý xong **{total}** bản ghi quá hạn.", icon=":material/task_alt:")

    cols = st.columns(5)
    for col, (key, title, _rule, _act, icon) in zip(cols, RETENTION_ITEMS):
        cnt = int(res.get(key, 0) or 0)
        color = "gray" if cnt == 0 else ("orange" if is_dry else "green")
        with col:
            _stat_card(icon, title, f":{color}[{cnt} bản ghi]")

    rows = [
        {
            "Nhóm dữ liệu": title,
            "Điều kiện quá hạn": rule,
            "Hành động": act,
            "Số lượng": int(res.get(key, 0) or 0),
        }
        for key, title, rule, act, _icon in RETENTION_ITEMS
    ]
    st.dataframe(
        rows,
        width="stretch",
        hide_index=True,
        column_config={
            "Số lượng": st.column_config.NumberColumn("Số lượng", format="%d bản ghi"),
        },
    )


def main():
    st.set_page_config(page_title="LearnHub", page_icon=":material/school:", layout="wide")

    if not st.session_state.get("token"):
        pg = st.navigation(
            [st.Page(page_login, title="Đăng nhập", icon=":material/login:", url_path="login", default=True)],
            position="hidden",
        )
        pg.run()
        return

    role = st.session_state.get("role", "user")
    email = st.session_state.get("email", "")

    if role == "dpo":
        pages = [
            st.Page(page_dpo_erasure, title="Duyệt yêu cầu xóa", icon=":material/fact_check:", url_path="dpo-erasure", default=True),
            st.Page(page_dpo_logs, title="Nhật ký truy cập", icon=":material/history:", url_path="dpo-logs"),
            st.Page(page_retention, title="Dọn dẹp dữ liệu", icon=":material/cleaning_services:", url_path="dpo-retention"),
            st.Page(page_privacy, title="Quyền riêng tư", icon=":material/policy:", url_path="privacy"),
        ]
    elif role == "support":
        pages = [
            st.Page(page_support, title="Tra cứu hồ sơ", icon=":material/support_agent:", url_path="support", default=True),
            st.Page(page_privacy, title="Quyền riêng tư", icon=":material/policy:", url_path="privacy"),
        ]
    else:
        pages = [
            st.Page(page_view, title="Dữ liệu cá nhân", icon=":material/person:", url_path="profile", default=True),
            st.Page(page_edit, title="Chỉnh sửa hồ sơ", icon=":material/edit:", url_path="edit"),
            st.Page(page_export, title="Xuất dữ liệu", icon=":material/download:", url_path="export"),
            st.Page(page_erasure, title="Xóa tài khoản", icon=":material/delete_forever:", url_path="erasure"),
            st.Page(page_privacy, title="Quyền riêng tư", icon=":material/policy:", url_path="privacy"),
        ]

    with st.sidebar:
        st.markdown("### :material/school: LearnHub")
        if email:
            st.caption(email)
        _render_role_badge(role)
        st.divider()

    pg = st.navigation(pages)

    with st.sidebar:
        st.divider()
        if st.button("Đăng xuất", icon=":material/logout:", width="stretch"):
            st.session_state.clear()
            st.rerun()

    pg.run()


if __name__ == "__main__":
    main()

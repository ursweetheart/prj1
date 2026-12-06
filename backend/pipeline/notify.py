"""New-lead notices (seq-5 #11–12, dfd-2-4 4.2). Email via SMTP when configured, otherwise a log line.
Never raises: a mail problem must not fail the visitor's request or lose the lead (the lead is already stored).

Env: D3_SMTP_HOST, D3_SMTP_PORT (587, STARTTLS), D3_SMTP_USER, D3_SMTP_PASSWORD, D3_SMTP_FROM, D3_SALES_EMAIL."""

import logging
import os
import smtplib
import json
import urllib.request
from email.message import EmailMessage

import psycopg

from pipeline import estimate
from pipeline.leads import get_lead, profile_summary
from pipeline.store import DSN

log = logging.getLogger("d3.leads")
log.setLevel(logging.INFO)
if not log.handlers:  # uvicorn configures only its own loggers; without this the INFO notice never reaches the log
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(levelname)s:     %(name)s %(message)s"))
    log.addHandler(_h)

SOURCE_VI = {"form": "Form liên hệ", "chat": "Trợ lý chat", "brief": "Bộ sưu tập (brief)", "estimate": "Ước tính chi phí"}
HOUSE_VI = {"can_ho": "Căn hộ / Chung cư", "nha_pho": "Nhà phố", "biet_thu": "Biệt thự", "van_phong": "Văn phòng",
            "thuong_mai": "Thương mại / Showroom", "khac": "Khác"}
BUDGET_VI = {"duoi_300tr": "Dưới 300 triệu", "300tr_700tr": "300 – 700 triệu", "700tr_1500tr": "700 triệu – 1,5 tỷ",
             "tren_1500tr": "Trên 1,5 tỷ", "chua_ro": "Chưa rõ"}
INTENT_VI = {"price": "hỏi giá", "appointment": "xin hẹn", "handoff": "trợ lý chưa trả lời được"}


def _smtp_ready() -> bool:
    return bool(os.getenv("D3_SMTP_HOST"))


def _send(to: str, subject: str, body: str):
    msg = EmailMessage()
    msg["From"] = os.getenv("D3_SMTP_FROM") or os.getenv("D3_SMTP_USER") or "no-reply@d3studio.local"
    msg["To"], msg["Subject"] = to, subject
    msg.set_content(body)
    with smtplib.SMTP(os.environ["D3_SMTP_HOST"], int(os.getenv("D3_SMTP_PORT", "587")), timeout=15) as s:
        s.starttls()
        if os.getenv("D3_SMTP_USER"):
            s.login(os.environ["D3_SMTP_USER"], os.getenv("D3_SMTP_PASSWORD", ""))
        s.send_message(msg)


def share_url(lead) -> str | None:
    """Link to the read-only copy a brief sent (/bo-suu-tap/xem/<code>), or None for other leads."""
    if not lead.get("bo_suu_tap_id"):
        return None
    with psycopg.connect(DSN) as c:
        row = c.execute("SELECT ma_chia_se FROM bo_suu_tap WHERE id = %s", (lead["bo_suu_tap_id"],)).fetchone()
    return row and f"{os.getenv('D3_FRONTEND_URL', '').rstrip('/')}/bo-suu-tap/xem/{row[0]}"


def _brief_lines(lead) -> list[str]:
    r = lead["request"] or {}
    area = r.get("dien_tich_m2")
    return [f"Loại nhà: {HOUSE_VI.get(r.get('loai_nha'), r.get('loai_nha') or '—')}",
            f"Diện tích: {f'{area:g} m²' if area else '—'}",
            f"Ngân sách: {BUDGET_VI.get(r.get('ngan_sach'), r.get('ngan_sach') or '—')}",
            f"Bộ sưu tập ({(r.get('tom_tat') or {}).get('n', 0)} ảnh): {(r.get('tom_tat') or {}).get('line') or '—'}",
            f"Xem bộ sưu tập: {share_url(lead)}"]


def _context_line(ngu_canh: dict | None) -> str:
    c = ngu_canh or {}
    if c.get("du_an"):
        return f"dự án {c['du_an']} (trang {c.get('trang', '/du-an/' + c['du_an'])})"
    if c.get("space_id"):
        return f"không gian #{c['space_id']} (trang {c.get('trang', '/khong-gian/' + str(c['space_id']))})"
    return f"trang {c.get('trang') or '(không rõ)'}"


def due_leads(now) -> list[int]:
    """act-4: deferred leads whose working period has started, marked as notified in the same statement (never twice)."""
    with psycopg.connect(DSN) as c:
        return [r[0] for r in c.execute("UPDATE lead SET da_thong_bao = true WHERE NOT da_thong_bao AND thong_bao_luc <= %s "
                                        "RETURNING id", (now,)).fetchall()]


def notify_new_lead(lead_id: int):
    """Tell the consultants: source, contact, context, profile summary. Log only id/source/summary (no phone, email)."""
    with psycopg.connect(DSN) as c:  # whoever sends it, it counts as done (a deferred one is never sent twice)
        c.execute("UPDATE lead SET da_thong_bao = true WHERE id = %s", (lead_id,))
    try:
        lead = get_lead(lead_id)
        if not lead:
            return
        summary = profile_summary(lead["ho_so_hanh_vi"])
        if lead["nguon"] == "brief":  # the photos the visitor chose say more than their browsing
            summary = ((lead["request"] or {}).get("tom_tat") or {}).get("line") or summary
        elif lead["nguon"] == "estimate" and lead["request"]:
            summary = estimate.vnd_range(lead["request"]["ket_qua"]["tong"])
        source = SOURCE_VI.get(lead["nguon"], lead["nguon"])
        sales = os.getenv("D3_SALES_EMAIL")
        if not (_smtp_ready() and sales):
            log.info("lead %s (%s) mới%s — chưa cấu hình email, xem tại /khach-hang",
                     lead_id, lead["nguon"], f": {summary}" if summary else "")
            return
        who = lead["ho_ten"] or "Khách"
        lines = [f"Nguồn: {source}" + (f" ({INTENT_VI.get(lead['intent'], lead['intent'])})" if lead["intent"] else ""),
                 f"Họ tên: {who}",
                 f"Điện thoại: {lead['so_dien_thoai'] or '—'}",
                 f"Email: {lead['email'] or '—'}"]
        if lead["contact"]:
            lines.append(f"Liên hệ để lại trong chat: {lead['contact']}")
        if lead["nguon"] == "brief":
            lines += [""] + _brief_lines(lead)
        elif lead["nguon"] == "estimate" and lead["request"]:
            lines += ["", "Ước tính khách đã xem:"] + estimate.text_lines(lead["request"]["dau_vao"], lead["request"]["ket_qua"])
        else:
            lines.append(f"Từ: {_context_line(lead['ngu_canh'])}")
        if lead["loi_nhan"]:
            lines += ["", "Lời nhắn:", lead["loi_nhan"]]
        if lead["ho_so_hanh_vi"]:
            lines += ["", f"Sở thích (khách đồng ý gửi): {profile_summary(lead['ho_so_hanh_vi'])}"]
            lines += [f"  - #{s['id']} {s['relative_path']}" for s in lead["ho_so_hanh_vi"].get("spaces", [])]
        if lead["conversation"]:
            lines += ["", "Hội thoại:"] + [f"  {'Khách' if m.get('role') == 'user' else 'Trợ lý'}: {m.get('content')}"
                                          for m in lead["conversation"] if isinstance(m, dict)]
        lines += ["", f"Xem tất cả khách tiềm năng: {os.getenv('D3_FRONTEND_URL', '').rstrip('/')}/khach-hang"]
        _send(sales, f"[D3] Khách tiềm năng mới #{lead_id} — {source}: {who}", "\n".join(lines))
    except Exception:
        log.exception("lead %s: could not notify the consultants", lead_id)


def confirm_to_visitor(lead_id: int):
    """Receipt to the visitor's own email (only when given and SMTP is set). No behaviour profile in it."""
    try:
        lead = get_lead(lead_id)
        if lead and lead["so_dien_thoai"]:  # seq-5 b11 / seq-7 b9: the receipt by SMS too (visitor-touchpoints)
            link = f" Xem lại bộ sưu tập: {share_url(lead)}" if lead["nguon"] == "brief" and share_url(lead) else ""
            send_sms(lead["so_dien_thoai"], "D3 Studio đã nhận yêu cầu của anh/chị, tư vấn viên sẽ liên hệ sớm." + link, lead_id)
        if not (lead and lead["email"] and _smtp_ready()):
            return
        body = (f"Chào {lead['ho_ten'] or 'anh/chị'},\n\n"
                "D3 Studio đã nhận yêu cầu tư vấn của anh/chị. Tư vấn viên sẽ liên hệ "
                f"qua số {lead['so_dien_thoai'] or 'anh/chị đã để lại'} trong thời gian sớm nhất.\n\n"
                + (f"Xem lại bộ sưu tập anh/chị đã gửi: {share_url(lead)}\n\n" if lead["nguon"] == "brief" else "")
                + "Cảm ơn anh/chị đã quan tâm.\nD3 Studio")
        subject = "D3 Studio đã nhận yêu cầu tư vấn của anh/chị"
        if lead["nguon"] == "estimate" and lead["request"]:  # the detailed estimate is what they asked for
            subject = "Bản ước tính chi phí từ D3 Studio"
            body = (f"Chào {lead['ho_ten'] or 'anh/chị'},\n\nĐây là bản ước tính chi tiết anh/chị đã yêu cầu:\n\n"
                    + "\n".join(estimate.text_lines(lead["request"]["dau_vao"], lead["request"]["ket_qua"]))
                    + "\n\nTư vấn viên sẽ liên hệ qua số " + (lead["so_dien_thoai"] or "anh/chị đã để lại")
                    + " để báo giá chính xác sau khi khảo sát.\n\nD3 Studio")
        _send(lead["email"], subject, body)
    except Exception:
        log.exception("lead %s: could not send the visitor confirmation", lead_id)


# ── Review: photos sent back (change review-return-reject; seq-6 b12) ───────────────────────────────────
KIND_VI = {"tra_ve": "Trả về nháp", "noi_bo": "Lưu nội bộ (không xuất bản)", "mo_lai": "Mở lại",
           "go_xuong": "Gỡ khỏi website, về nháp để sửa", "go_noi_bo": "Gỡ khỏi website, lưu nội bộ",
           "loai_bo": "Loại bỏ (tải nhầm)", "khoi_phuc": "Khôi phục về nháp"}
review_log = logging.getLogger("d3.review")
review_log.setLevel(logging.INFO)
if not review_log.handlers:
    _rh = logging.StreamHandler()
    _rh.setFormatter(logging.Formatter("%(levelname)s:     %(name)s %(message)s"))
    review_log.addHandler(_rh)


def uploaders(space_ids) -> dict:
    """space id -> email of whoever uploaded it (its latest 'ingest' log row); photos ingested by scripts have none."""
    with psycopg.connect(DSN) as c:
        rows = c.execute("SELECT DISTINCT ON (l.space_id) l.space_id, u.email FROM review_log l JOIN app_user u ON u.id = l.user_id "
                         "WHERE l.action = 'ingest' AND l.space_id = ANY(%s) ORDER BY l.space_id, l.at DESC",
                         (list(space_ids),)).fetchall()
    return dict(rows)


def notify_returned(items, by: str):
    """items: [(space_id, relative_path, kind, reason)]. One message per uploader; never raises."""
    try:
        owner = uploaders([i[0] for i in items])
        groups: dict = {}
        for sid, path, kind, reason in items:
            groups.setdefault(owner.get(sid), []).append((sid, path, kind, reason))
        site = os.getenv("D3_FRONTEND_URL", "").rstrip("/")
        for to, rows in groups.items():
            lines = [f"{by} đã chuyển {len(rows)} ảnh của bạn:", ""]
            lines += [f"- #{sid} {path}: {KIND_VI.get(kind, kind)}. Lý do: {reason}" for sid, path, kind, reason in rows]
            lines += ["", f"Xem và sửa tại: {site}/quan-tri"]
            if to and _smtp_ready():
                try:
                    _send(to, f"[D3] {len(rows)} ảnh bị trả về", "\n".join(lines))
                    continue
                except Exception:
                    review_log.exception("could not email %s about %d returned photos", to, len(rows))
            review_log.info("%d ảnh (%s) — %s: %s", len(rows), ", ".join(f"#{r[0]}" for r in rows),
                            to or "không rõ người tải lên", "; ".join(f"{KIND_VI.get(r[2], r[2])}: {r[3]}" for r in rows))
    except Exception:
        review_log.exception("could not notify about returned photos")


# ── Password links (change account-invites-reset; UC24, seq-19 b7, b10) ─────────────────────────────────
auth_log = logging.getLogger("d3.auth")
auth_log.setLevel(logging.INFO)
if not auth_log.handlers:
    _ah = logging.StreamHandler()
    _ah.setFormatter(logging.Formatter("%(levelname)s:     %(name)s %(message)s"))
    auth_log.addHandler(_ah)
ROLE_VI = {"visitor": "Khách", "architect": "Kiến trúc sư", "content": "Nội dung", "sales": "Kinh doanh",
           "lead_architect": "KTS trưởng", "admin": "Quản trị viên"}


def send_invitation(email: str, role: str, link: str, by: str) -> bool:
    """True when emailed. Without SMTP the caller shows the link to the admin instead (never logged)."""
    if not _smtp_ready():
        auth_log.info("invitation for %s created by %s; email not configured, link shown to the admin", email, by)
        return False
    try:
        _send(email, "D3 Studio mời bạn tham gia",
              f"Chào bạn,\n\n{by} mời bạn tham gia trang quản trị D3 Studio với vai trò {ROLE_VI.get(role, role)}.\n\n"
              f"Đặt mật khẩu để kích hoạt tài khoản (liên kết dùng được một lần, trong 72 giờ):\n{link}\n\n"
              "Nếu bạn không chờ lời mời này, hãy bỏ qua thư.\n\nD3 Studio")
    except Exception:  # the account exists already: the admin gets the link to pass on instead
        auth_log.exception("invitation for %s: could not send", email)
        return False
    return True


def send_reset(user_id: int, email: str, link: str):
    """Background task; never raises. Without SMTP the link goes to the server log (dev / demo only)."""
    try:
        if not _smtp_ready():
            auth_log.info("password reset for account #%s (email not configured): %s", user_id, link)
            return
        _send(email, "Đặt lại mật khẩu D3 Studio",
              f"Chào bạn,\n\nĐặt lại mật khẩu tại liên kết dưới đây (dùng được một lần, trong 1 giờ):\n{link}\n\n"
              "Nếu không phải bạn yêu cầu, hãy bỏ qua thư này; mật khẩu hiện tại vẫn giữ nguyên.\n\nD3 Studio")
    except Exception:
        auth_log.exception("password reset for account #%s: could not send", user_id)


def notify_handover(kind: str, items, by: str):
    """seq-6 b4 / b7 (publishing-workflow): kind 'bien_tap' -> content staff, 'duyet' -> lead architects; one email each."""
    role, what = ("content", "Chờ biên tập") if kind == "bien_tap" else ("lead_architect", "Chờ duyệt")
    with psycopg.connect(DSN) as c:
        to = [r[0] for r in c.execute("SELECT email FROM app_user WHERE role = %s AND NOT bi_khoa", (role,)).fetchall()]
    body = "\n".join([f"{by} vừa chuyển {len(items)} ảnh sang «{what}»:", *[f"- #{sid} {path}" for sid, path in items]])
    for email in to:
        if not _smtp_ready():
            log.info("handover email skipped (email not configured): %s, %d photo(s)", email, len(items))
            continue
        _send(email, f"[D3] {len(items)} ảnh {what}", body)


# ── SMS (visitor-touchpoints; seq-5 b11, seq-7 b9, act-8) ────────────────────────────────────────────────────────────
def mask_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    return "*" * max(len(digits) - 3, 0) + digits[-3:]


def send_sms(phone: str, text: str, lead_id: int | None = None) -> str:
    """Send through the configured gateway (D3_SMS_URL + D3_SMS_TOKEN: a JSON POST {to, content} with Bearer auth).
    Without one nothing is sent. Every attempt is logged with the number masked. -> da_gui | chua_cau_hinh | loi"""
    url, token = os.getenv("D3_SMS_URL", "").strip(), os.getenv("D3_SMS_TOKEN", "").strip()
    status, error = "chua_cau_hinh", None
    if url and token:
        try:
            req = urllib.request.Request(url, data=json.dumps({"to": phone, "content": text}).encode(), method="POST",
                                         headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
            with urllib.request.urlopen(req, timeout=10) as res:
                status = "da_gui" if 200 <= res.status < 300 else "loi"
                error = None if status == "da_gui" else f"HTTP {res.status}"
        except Exception as e:  # the visitor's request has already succeeded; only the receipt failed
            status, error = "loi", f"{type(e).__name__}: {e}"[:300]
    with psycopg.connect(DSN) as c:
        c.execute("INSERT INTO tin_nhan_sms (lead_id, so_che, noi_dung, trang_thai, loi) VALUES (%s, %s, %s, %s, %s)",
                  (lead_id, mask_phone(phone), text, status, error))
    if status == "loi":
        log.warning("lead %s: SMS not sent (%s)", lead_id, error)
    return status

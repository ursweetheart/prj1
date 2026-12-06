#!/usr/bin/env python3
"""Diagrams drawn for the report, written as draw.io files into figures/src (then exported by build_figures.py):

- act-5-tim-anh, class-1-noi-dung: redrawn, the team's files of the same name are corrupt (also on Drive);
  act-5 follows seq-8 and POST /search/image, class-1 the content classes of class-6.
- erd: the main tables of backend/schema.sql and their foreign keys.
- kien-truc, trien-khai: the system's layers and its Docker deployment.

Run from docs/bao-cao:  python3 tools/new_diagrams.py && python3 tools/build_figures.py --only act-5-tim-anh ...
"""

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / "figures" / "src"
FONT = "fontFamily=Helvetica;fontSize=12;"


class Diagram:
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 0

    def _id(self):
        self.n += 1
        return f"n{self.n}"

    def box(self, label, x, y, w, h, style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"):
        i = self._id()
        self.cells.append(f'<mxCell id="{i}" value="{escape(label, {chr(34): "&quot;"})}" style="{style}{FONT}" '
                          f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return i

    def line(self, a, b, label="", style="endArrow=block;endFill=1;html=1;rounded=0;edgeStyle=orthogonalEdgeStyle;",
             points=()):
        i = self._id()
        pts = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in points)
        geo = f'<mxGeometry relative="1" as="geometry">{f"<Array as={chr(34)}points{chr(34)}>{pts}</Array>" if pts else ""}</mxGeometry>'
        self.cells.append(f'<mxCell id="{i}" value="{escape(label)}" style="{style}{FONT}" edge="1" parent="1" '
                          f'source="{a}" target="{b}">{geo}</mxCell>')
        return i

    def save(self):
        body = "".join(self.cells)
        xml = (f'<mxfile host="drawio"><diagram id="{self.name}" name="{self.name}"><mxGraphModel grid="0" page="0">'
               f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram></mxfile>')
        (OUT / f"{self.name}.drawio").write_text(xml, encoding="utf-8")


LANE = "swimlane;startSize=30;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontStyle=1;"
ACT = "rounded=1;whiteSpace=wrap;html=1;arcSize=30;fillColor=#dae8fc;strokeColor=#6c8ebf;"
DEC = "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;"
START = "ellipse;html=1;fillColor=#000000;strokeColor=#000000;"
END = "ellipse;html=1;shape=doubleEllipse;fillColor=#000000;strokeColor=#000000;"
NOTE = "shape=note;whiteSpace=wrap;html=1;size=14;fillColor=#fff2cc;strokeColor=#d6b656;align=left;spacingLeft=6;"


def act5():
    d = Diagram("act-5-tim-anh")
    d.box("Khách tham quan", 0, 0, 380, 1010, LANE)
    d.box("Hệ thống", 380, 0, 480, 1010, LANE)
    s = d.box("", 175, 45, 30, 30, START)
    a1 = d.box("Mở trang Không gian, chọn «Tìm bằng ảnh»", 90, 100, 200, 50, ACT)
    a2 = d.box("Chọn ảnh JPG / PNG / WEBP (tối đa 8 MB)", 90, 185, 200, 50, ACT)
    h1 = d.box("Kiểm tra định dạng và dung lượng ảnh", 500, 185, 220, 50, ACT)
    q1 = d.box("Hợp lệ?", 560, 265, 100, 70, DEC)
    e1 = d.box("Báo lỗi định dạng / dung lượng", 90, 270, 200, 50, ACT)
    h2 = d.box("Sinh embedding SigLIP2 trong bộ nhớ (ảnh không được lưu)", 500, 365, 220, 55, ACT)
    q2 = d.box("Là ảnh nội thất?", 550, 450, 120, 80, DEC)
    e2 = d.box("Từ chối lịch sự, đề nghị tải ảnh khác", 90, 465, 200, 50, ACT)
    h3 = d.box("Suy ra phong cách, tông màu từ các ảnh gần nhất trong thư viện", 500, 560, 220, 55, ACT)
    h4 = d.box("Tìm k không gian đã đăng gần nhất (tối đa 2 ảnh mỗi dự án)", 500, 645, 220, 55, ACT)
    h5 = d.box("Sinh lý do khớp từ các nhãn trùng", 500, 730, 220, 50, ACT)
    k1 = d.box("Xem đặc điểm của ảnh và danh sách kết quả kèm lý do", 90, 730, 200, 55, ACT)
    k2 = d.box("Mở một không gian hoặc lưu vào bộ sưu tập", 90, 830, 200, 50, ACT)
    end = d.box("", 175, 940, 30, 30, END)
    d.box("Ảnh tải lên chỉ dùng để tính embedding rồi bỏ đi, không ghi vào cơ sở dữ liệu", 640, 870, 200, 70, NOTE)
    for a, b, lab in [(s, a1, ""), (a1, a2, ""), (a2, h1, ""), (h1, q1, ""), (q1, h2, "Có"), (q1, e1, "Không"),
                      (h2, q2, ""), (q2, h3, "Có"), (q2, e2, "Không"), (h3, h4, ""), (h4, h5, ""), (h5, k1, ""),
                      (k1, k2, ""), (k2, end, "")]:
        d.line(a, b, lab)
    d.line(e1, a2, "", "endArrow=block;endFill=1;html=1;edgeStyle=orthogonalEdgeStyle;exitX=0;exitY=0.5;entryX=0;entryY=0.5;",
           points=[(60, 295), (60, 210)])
    d.line(e2, end, "", "endArrow=block;endFill=1;html=1;edgeStyle=orthogonalEdgeStyle;exitX=0;exitY=0.5;entryX=0;entryY=0.5;",
           points=[(40, 490), (40, 955)])
    d.save()


CLS = "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=6;fillColor=#ffffff;strokeColor=#333333;"


def uml(name, attrs, methods=()):
    html = f'<p style="text-align:center;margin:4px 0"><b>{name}</b></p><hr>' + "<br>".join(attrs)
    if methods:
        html += "<hr>" + "<br>".join(methods)
    return html


def class1():
    d = Diagram("class-1-noi-dung")
    du_an = d.box(uml("DuAn", ["PK ma : uuid", "FK ma_kts : uuid", "+ ten : string", "+ duong_dan : string {unique}",
                               "+ trang_thai : string", "+ dien_tich : float", "+ so_phong_ngu : int",
                               "+ du_an_bat_dong_san : string", "+ nam_hoan_thanh : int", "+ so_ngay_thi_cong : int",
                               "+ khoang_dau_tu : string", "+ thuyet_minh : text", "+ da_xac_nhan_quyen_cong_bo : boolean",
                               "+ ngay_xuat_ban : datetime"], ["+ doiTrangThai(trangThai)", "+ xuatBan()"]),
                  0, 0, 250, 330, CLS)
    kg = d.box(uml("KhongGian", ["PK ma : uuid", "FK ma_du_an : uuid", "FK ma_anh_dai_dien : uuid", "+ ten : string",
                                 "+ loai_khong_gian : string", "+ dien_tich : float", "+ thu_tu_hien_thi : int",
                                 "+ mo_ta : text", "+ dai_mau_chu_dao : json"], ["+ ganNhan(giaTri)"]),
               360, 0, 240, 240, CLS)
    anh = d.box(uml("Anh", ["PK ma : uuid", "FK ma_khong_gian : uuid", "+ duong_dan_goc : string",
                            "+ cac_kich_thuoc : json", "+ chieu_rong : int", "+ chieu_cao : int", "+ alt_text : string",
                            "+ loai_anh : string", "+ ma_goc_chup : string", "+ thu_tu : int"], ["+ taoKichThuoc()"]),
                360, 330, 240, 250, CLS)
    hs = d.box(uml("Hotspot", ["PK ma : uuid", "FK ma_anh : uuid", "FK ma_mon_do : uuid", "+ toa_do_x : float",
                               "+ toa_do_y : float", "+ nguon_tao : string", "+ do_tin_cay : float"]),
               720, 345, 220, 170, CLS)
    md = d.box(uml("MonDo", ["PK ma : uuid", "+ ten : string", "+ phan_loai : string", "+ kieu_dang : string",
                             "+ vat_lieu : string", "+ mau_sac : string", "+ nha_cung_cap : string"]),
               720, 30, 220, 185, CLS)
    comp = "endArrow=none;startArrow=diamondThin;startFill=1;startSize=14;html=1;edgeStyle=orthogonalEdgeStyle;"
    d.line(du_an, kg, "gồm   1 .. 1..n", comp)
    d.line(kg, anh, "có   1 .. 1..n", comp + "exitX=0.3;exitY=1;entryX=0.3;entryY=0;")
    d.line(anh, kg, "ảnh đại diện   0..1 .. 0..1",
           "endArrow=none;html=1;edgeStyle=orthogonalEdgeStyle;exitX=0.75;exitY=0;entryX=0.75;entryY=1;")
    d.line(anh, hs, "chứa   1 .. n", comp)
    d.line(md, hs, "được gắn tại   1 .. n", "endArrow=none;html=1;edgeStyle=orthogonalEdgeStyle;")
    d.save()


TABLE = ("swimlane;fontStyle=1;startSize=26;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;align=center;"
         "childLayout=stackLayout;horizontal=1;resizeParent=1;")
ROWS = "text;html=1;align=left;verticalAlign=top;spacingLeft=6;fillColor=#ffffff;strokeColor=#6c8ebf;"

ERD_TABLES = {  # name: (x, y, columns); placed by hand so that linked tables sit next to each other
    "chieu_phan_loai": (0, 0, ["PK id", "ma_dinh_danh (unique)", "ten", "bat_buoc", "cho_phep_nhieu_gia_tri",
                               "hien_thi_cho_khach", "thu_tu"]),
    "gia_tri_phan_loai": (0, 200, ["PK id", "FK chieu_id", "ma_dinh_danh", "ten", "mo_ta", "tu_dong_nghia"]),
    "space_gia_tri": (0, 380, ["PK,FK space_id", "PK,FK gia_tri_id", "nguon"]),
    "du_an": (290, 0, ["PK slug", "ten", "loai", "nam", "dien_tich_m2", "so_phong_ngu", "muc_dau_tu", "thuyet_minh"]),
    "space": (290, 220, ["PK id", "FK du_an_slug", "relative_path (unique)", "space_type, design_style",
                         "caption, alt_text", "palette (jsonb)", "hotspots (jsonb)", "review_status",
                         "embedding vector(768)", "ngay_xuat_ban"]),
    "space_text": (290, 480, ["PK,FK space_id", "noi_dung", "embedding vector(768)", "mo_hinh"]),
    "su_kien": (290, 640, ["PK id", "FK phien_id", "FK space_id", "loai", "gia_tri (jsonb)", "thoi_gian_dung_ms",
                           "do_sau_cuon"]),
    "app_user": (580, 0, ["PK id", "email (unique)", "password_hash", "google_sub, facebook_id", "role", "ho_ten",
                          "bi_khoa, phien_tu"]),
    "review_log": (580, 200, ["PK id", "FK space_id", "FK user_id", "action", "truoc, sau", "created_at"]),
    "bo_suu_tap_anh": (580, 380, ["PK,FK bo_suu_tap_id", "PK,FK space_id", "ghi_chu"]),
    "mon_do": (580, 560, ["PK id", "ten, ten_khoa", "phan_loai", "kieu_dang, vat_lieu, mau_sac",
                          "nha_cung_cap", "FK dich_vu_id"]),
    "lead": (870, 0, ["PK id", "FK phien_id", "FK bo_suu_tap_id", "FK hoi_thoai_id", "nguon",
                      "ho_ten, so_dien_thoai, email", "ngu_canh, ho_so_hanh_vi", "status"]),
    "bo_suu_tap": (870, 380, ["PK id", "FK nguoi_dung_id", "loai (dang_luu / da_gui)", "ma_chia_se", "tom_tat"]),
    "kb_chunk": (870, 560, ["PK id", "kind", "title", "cum_tu_khop", "content", "embedding vector(768)",
                            "trang_thai"]),
    "phien_truy_cap": (1160, 0, ["PK id", "ma_thiet_bi", "da_dong_y_thu_thap", "bat_dau, ket_thuc"]),
    "hoi_thoai": (1160, 210, ["PK id", "FK phien_id", "rang_buoc (jsonb)", "da_chuyen_nguoi_that", "bat_dau"]),
    "tin_nhan": (1160, 390, ["PK id", "FK hoi_thoai_id", "vai_tro", "noi_dung", "nguon", "diem_cao_nhat"]),
    "khoang_trong_tri_thuc": (1160, 560, ["PK id", "FK kb_chunk_id", "cau_hoi", "trang_thai"]),
}
T, B, L, R = (0.5, 0), (0.5, 1), (0, 0.5), (1, 0.5)
# (child, parent, exit side on the child, entry side on the parent, waypoints)
ERD_LINKS = [
    ("gia_tri_phan_loai", "chieu_phan_loai", T, B, ()), ("space_gia_tri", "gia_tri_phan_loai", T, B, ()),
    ("space_gia_tri", "space", R, (0, 0.95), ()), ("space", "du_an", T, B, ()), ("space_text", "space", T, B, ()),
    ("review_log", "space", L, (1, 0.37), ()), ("review_log", "app_user", T, B, ()),
    ("bo_suu_tap_anh", "space", L, (1, 0.84), ()), ("bo_suu_tap_anh", "bo_suu_tap", R, (0, 0.355), ()),
    ("bo_suu_tap", "app_user", (0, 0.1), R, ((845, 392), (845, 80))), ("lead", "bo_suu_tap", B, T, ()),
    ("lead", "phien_truy_cap", (1, 0.3), L, ()), ("lead", "hoi_thoai", (1, 0.84), L, ()),
    ("hoi_thoai", "phien_truy_cap", T, B, ()), ("tin_nhan", "hoi_thoai", T, B, ()),
    ("mon_do", "kb_chunk", R, L, ()), ("khoang_trong_tri_thuc", "kb_chunk", L, R, ()),
    ("su_kien", "space", L, (0, 0.37), ((265, 720), (265, 300))),
    ("su_kien", "phien_truy_cap", B, R, ((370, 830), (1420, 830), (1420, 53))),
]


def _height(cols):
    return 26 + 18 * len(cols) + 8


def erd():
    d = Diagram("erd")
    ids = {}
    for name, (x, y, cols) in ERD_TABLES.items():
        h = _height(cols)
        tid = d.box(name, x, y, 230, h, TABLE)
        d.cells.append(f'<mxCell id="{tid}r" value="{escape("<br>".join(cols))}" style="{ROWS}{FONT}" vertex="1" '
                       f'parent="{tid}"><mxGeometry y="26" width="230" height="{h - 26}" as="geometry"/></mxCell>')
        ids[name] = tid
    for child, parent, (ex, ey), (nx, ny), pts in ERD_LINKS:
        d.line(ids[child], ids[parent], "",
               "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=ERmandOne;startArrow=ERmany;endFill=0;"
               f"startFill=0;strokeColor=#555555;exitX={ex};exitY={ey};entryX={nx};entryY={ny};", points=pts)
    d.line(ids["space"], ids["mon_do"], "hotspots[].mon_do_id",
           "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;dashed=1;endArrow=open;strokeColor=#999999;"
           "exitX=1;exitY=0.98;entryX=0;entryY=0.5;labelBackgroundColor=#ffffff;", points=((550, 430), (550, 640)))
    d.save()


LAYER = "rounded=0;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;verticalAlign=top;fontStyle=1;"
MOD = "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"
EXT = "rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;"
DB = "shape=cylinder3;whiteSpace=wrap;html=1;size=12;fillColor=#d5e8d4;strokeColor=#82b366;"


def kien_truc():
    d = Diagram("kien-truc")
    ui = d.box("Tầng giao diện: Vue 3 SPA (src/)", 0, 0, 900, 120, LAYER)
    for i, t in enumerate(["Trang khách: trang chủ, dự án, không gian, trắc nghiệm, bộ sưu tập, liên hệ",
                           "Trang quản trị: duyệt ảnh, phân loại, tri thức, món đồ, hội thoại",
                           "Trang kinh doanh: khách tiềm năng, xu hướng, hiệu quả dự án",
                           "Dùng chung: api.js (JWT), router (phân quyền), bộ ghi sự kiện, trợ lý chat"]):
        d.box(t, 15 + i * 222, 35, 205, 70, MOD)
    web = d.box("nginx: phục vụ /prj1/, chuyển tiếp /api và /images", 250, 145, 400, 35,
                "rounded=1;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;")
    svc = d.box("Tầng dịch vụ: FastAPI (api.py, auth.py, ratelimit.py) – 113 endpoint REST", 0, 205, 900, 215, LAYER)
    mods = ["processor: xử lý ảnh, gán nhãn", "search, explain: tìm bằng chữ / ảnh / tương tự",
            "assistant, topic_guard: trợ lý RAG", "taxonomy, taxonomy_admin, discovery, value_suggest",
            "leads, intake, notify, hours: khách tiềm năng", "bo_suu_tap, quiz, projects, items",
            "behaviour, rollup, trends, taste_groups", "weekly_report, project_stats, home_suggestions",
            "accounts, password_links: tài khoản"]
    for i, t in enumerate(mods):
        d.box(t, 15 + (i % 5) * 176, 240 + (i // 5) * 80, 165, 65, MOD)
    d.box("Bộ lập lịch nội bộ (asyncio): báo cáo tuần, tổng hợp hằng đêm, xoá hội thoại 90 ngày",
          540, 320, 345, 65, "rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;")
    db = d.box("PostgreSQL 16 + pgvector (44 bảng, vector 768 chiều)", 30, 460, 300, 90, DB)
    ai = d.box("Mô hình cục bộ: YOLOv8s (đồ vật), SigLIP2 ViT-B-16 (embedding ảnh và chữ)", 360, 460, 260, 90, EXT)
    vx = d.box("Google Vertex AI: Gemma 4, text-multilingual-embedding-002", 650, 460, 250, 90, EXT)
    d.box("Dịch vụ ngoài khác: Google / Facebook OAuth, SMTP, cổng SMS", 650, 570, 250, 50, EXT)
    both = "endArrow=block;endFill=1;html=1;startArrow=block;startFill=1;"
    d.line(ui, web, "HTTP/JSON", both)
    d.line(web, svc, "", both)
    for target, lab in ((db, "SQL"), (ai, "gọi trong tiến trình"), (vx, "HTTPS")):
        d.line(svc, target, lab, both)
    d.save()


NODE = ("shape=cube;whiteSpace=wrap;html=1;size=12;verticalAlign=top;align=left;spacingLeft=8;spacingTop=14;"
        "fillColor=#f5f5f5;strokeColor=#666666;fontStyle=1;")
ART = "rounded=0;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;align=left;spacingLeft=6;"


def trien_khai():
    d = Diagram("trien-khai")
    d.box("«device» Máy người dùng", 0, 120, 220, 150, NODE)
    br = d.box("«artifact» Trình duyệt web<br>SPA Vue (base /prj1/)", 15, 170, 190, 70, ART)
    gh = d.box("«execution env» GitHub Pages<br><span style='font-weight:normal'>bản tĩnh (dist/), không có backend</span>",
               0, 340, 220, 90, NODE)
    d.box("«device» Máy chủ chạy Docker Compose (project prj1)", 300, 0, 560, 470, NODE)
    web = d.box("«container» web<br>nginx 1.27-alpine, cổng 8080→80<br>dist/ của Vite, chuyển tiếp /api, /images",
                320, 50, 240, 90, ART)
    be = d.box("«container» backend<br>Python 3.12, FastAPI + Uvicorn, cổng 8001<br>torch 2.6 CPU, YOLOv8s, SigLIP2<br>"
               "volume: models/, image_d3/, sa-key.json", 320, 190, 520, 100, ART)
    db = d.box("«container» db<br>pgvector/pgvector:pg16, cổng 5432<br>volume prj1_pgdata, schema.sql", 320, 340, 300, 90,
               ART)
    d.box("«device» Dịch vụ đám mây", 940, 60, 260, 380, NODE)
    vx = d.box("Google Vertex AI (HTTPS, service account)<br>Gemma 4, embedding", 955, 110, 230, 60, ART)
    oa = d.box("Google / Facebook OAuth 2.0", 955, 200, 230, 45, ART)
    sm = d.box("Máy chủ SMTP (STARTTLS)", 955, 275, 230, 45, ART)
    sms = d.box("Cổng SMS, HTTPS JSON (tuỳ chọn)", 955, 350, 230, 45, ART)
    st = "endArrow=open;html=1;edgeStyle=orthogonalEdgeStyle;labelBackgroundColor=#ffffff;"
    d.line(br, web, "HTTP :8080", st + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;", points=((270, 205), (270, 95)))
    d.line(br, gh, "HTTPS", st + "exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
    d.line(web, be, "/api, /images → :8001", st + "exitX=0.5;exitY=1;entryX=0.231;entryY=0;")
    d.line(be, db, "psycopg 3 / SQL", st + "exitX=0.288;exitY=1;entryX=0.5;entryY=0;")
    for t, ey, x, ty in [(vx, 0.1, 880, 140), (oa, 0.32, None, 222), (sm, 0.6, 920, 297), (sms, 0.9, 900, 372)]:
        pts = () if x is None else ((x, 190 + ey * 100), (x, ty))
        d.line(be, t, "", st + f"exitX=1;exitY={ey};entryX=0;entryY=0.5;", points=pts)
    d.save()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (act5, class1, erd, kien_truc, trien_khai):
        f()

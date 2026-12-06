W, H = 1560, 690
FWD, BACK, INT, DIS, PUB = "#c96442", "#6b6a65", "#b7791f", "#b53333", "#17a34a"
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Inter, Segoe UI, sans-serif">',
     '<rect width="100%" height="100%" fill="#faf9f5"/>', '<defs>']
for n, c in (("f", FWD), ("b", BACK), ("i", INT), ("d", DIS)):
    o.append(f'<marker id="{n}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>')
o.append('</defs>')

def box(cx, w, y, h, name, code, note, edge="#3d3d3a", fill="#ffffff", edits=()):
    x = cx - w / 2
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{edge}" stroke-width="2"/>')
    o.append(f'<text x="{cx}" y="{y+30}" text-anchor="middle" font-size="17" font-weight="700" fill="#141413">{name}</text>')
    o.append(f'<text x="{cx}" y="{y+50}" text-anchor="middle" font-size="12" font-family="monospace" fill="#87867f">{code}</text>')
    o.append(f'<text x="{cx}" y="{y+72}" text-anchor="middle" font-size="12.5" fill="#3d3d3a">{note}</text>')
    if edits:
        o.append(f'<line x1="{x+14}" y1="{y+84}" x2="{x+w-14}" y2="{y+84}" stroke="#e5e3da"/>')
    for i, e in enumerate(edits):  # stage-scoped-editing: who may change what at this stage
        o.append(f'<text x="{cx}" y="{y+102+i*17}" text-anchor="middle" font-size="12" fill="{"#87867f" if e.startswith("không") else "#2c6e9b"}">✎ {e}</text>')

def path(d, c, m, dash=False):
    o.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2.2" marker-end="url(#{m})"' + (' stroke-dasharray="7 5"' if dash else '') + '/>')

def text(x, y, s, c="#141413", anchor="middle", size=13, weight=500):
    o.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{c}">{s}</text>')

Y, BH = 140, 132
C = {"loai_bo": 105, "draft": 330, "editing": 550, "in_review": 770, "approved": 990, "cleared": 1210, "published": 1430}
box(C["loai_bo"], 150, Y, BH, "Đã loại bỏ", "loai_bo", "không xóa dữ liệu", DIS, "#fbeeee", ("không ai sửa",))
box(C["draft"], 170, Y, BH, "Nháp", "draft", "→ KTS · đủ nhãn bắt buộc", edits=("nhãn: KTS", "mô tả: KTS"))
box(C["editing"], 170, Y, BH, "Chờ biên tập", "editing", "→ NV nội dung", edits=("mô tả: NV nội dung, KTS",))
box(C["in_review"], 170, Y, BH, "Chờ duyệt", "in_review", "→ KTS trưởng", edits=("nhãn: KTS trưởng", "mô tả: NV nội dung"))
box(C["approved"], 170, Y, BH, "Đã duyệt", "approved", "→ KTS trưởng, ✔ chủ nhà", edits=("không ai sửa",))
box(C["cleared"], 170, Y, BH, "Đã xác nhận quyền", "cleared", "→ KTS trưởng", edits=("không ai sửa",))
box(C["published"], 170, Y, BH, "Đã đăng", "published", "khách thấy · vào trợ lý", PUB, "#edf7ef", ("không ai sửa",))
box(1100, 280, 470, 80, "Lưu nội bộ", "noi_bo", "không bao giờ công khai", INT, "#fbf4e6")

mid = Y + BH / 2
for a, b in (("draft", "editing"), ("editing", "in_review"), ("in_review", "approved"), ("approved", "cleared"), ("cleared", "published")):
    path(f"M{C[a]+85},{mid} L{C[b]-87},{mid}", FWD, "f")
# discard / restore between Đã loại bỏ and Nháp
path(f"M{C['draft']-85},{mid-15} L{C['loai_bo']+77},{mid-15}", DIS, "d")
path(f"M{C['loai_bo']+75},{mid+15} L{C['draft']-87},{mid+15}", DIS, "d", True)
text(50, Y + BH + 24, "← Loại bỏ (KTS, kèm lý do)", DIS, "start", 12.5)
text(50, Y + BH + 42, "Khôi phục → (kèm lý do)", DIS, "start", 12.5)
# internal photos the studio no longer keeps (lead architect)
path(f"M{1000},{550} L{1000},{572} L{38},{572} L{38},{Y+BH+2}", DIS, "d")
text(640, 565, "Loại bỏ ảnh không còn giữ · KTS trưởng · kèm lý do", DIS, size=12.5)
# return to draft (bus above the row)
bus = 98
for k in ("editing", "in_review", "approved", "cleared"):
    o.append(f'<path d="M{C[k]},{Y} L{C[k]},{bus}" stroke="{BACK}" stroke-width="2.2" fill="none" stroke-dasharray="7 5"/>')
path(f"M{C['cleared']},{bus} L{C['draft']+30},{bus} L{C['draft']+30},{Y-2}", BACK, "b", True)
text(880, bus - 9, "Trả về nháp · KTS trưởng · kèm lý do", BACK)
# take down to draft (outer arc)
top = 48
path(f"M{C['published']},{Y} L{C['published']},{top} L{C['draft']-30},{top} L{C['draft']-30},{Y-2}", BACK, "b", True)
text(880, top - 9, "Gỡ khỏi website để sửa · KTS trưởng · kèm lý do (xóa khỏi tri thức trợ lý)", BACK)
# to internal
for k in ("approved", "cleared"):
    path(f"M{C[k]},{Y+BH} L{C[k]},{468}", INT, "i", True)
text(1100, 360, "Lưu nội bộ", INT, weight=700)
text(1100, 378, "chủ nhà không đồng ý", INT, size=12.5)
path(f"M{C['published']},{Y+BH} L{C['published']},{510} L{1242},{510}", INT, "i", True)
text(C["published"] + 12, 395, "Gỡ, giữ nội bộ", INT, "start", weight=700)
text(C["published"] + 12, 413, "khách rút đồng ý", INT, "start", size=12.5)
# reopen
path(f"M{960},{510} L{C['draft']},{510} L{C['draft']},{Y+BH+2}", INT, "i", True)
text(640, 502, "Mở lại về Nháp · KTS trưởng · kèm lý do", INT)
# legend
ly = 625
for i, (c, dash, s) in enumerate(((FWD, False, "Tiến một bước (nút «Chuyển sang…»)"), (BACK, True, "Lùi về Nháp"),
                                  (INT, True, "Vào / ra Lưu nội bộ"), (DIS, False, "Loại bỏ (ảnh tải nhầm / không còn giữ)"))):
    x = 40 + i * 330
    o.append(f'<line x1="{x}" y1="{ly-4}" x2="{x+40}" y2="{ly-4}" stroke="{c}" stroke-width="2.6"' + (' stroke-dasharray="7 5"' if dash else '') + '/>')
    text(x + 50, ly, s, "#3d3d3a", "start", 13, 400)
text(40, ly + 34, "→ ai được bấm «Chuyển sang…» · ✎ ai được sửa (nhãn = nhãn, vật liệu, hotspot; mô tả = mô tả, alt text; KTS trưởng làm được việc của KTS; quản trị viên sửa mọi bước).   Mọi đường lùi: lý do ≥ 5 ký tự · ghi review_log · nhiều ảnh thì tất cả hoặc không", "#87867f", "start", 12.5, 400)
o.append("</svg>")
open(__import__("sys").argv[1], "w").write("\n".join(o))

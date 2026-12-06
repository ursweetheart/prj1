#!/usr/bin/env python3
"""Figures for the report.

1. Copies the team's draw.io diagrams (docs/diagrams/project 1) into figures/src as plain XML, dropping the
   cost-estimate feature the site no longer has (UC10, BFD 2.6, D8) and renumbering the BFD (no gap at 1.5 / 4).
2. Exports every diagram in figures/src (copies and the ones drawn for the report) to figures/<name>.png
   with the draw.io CLI; a diagram with several pages gives <name>-1.png, <name>-2.png, ...

Run from docs/bao-cao:  python3 tools/build_figures.py [--only name ...]
"""

import base64
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parent / "diagrams" / "project 1"
FIG = HERE / "figures"
OUT_SRC = FIG / "src"

# (name in the report, source file, edits). Edits: ("drop", label prefixes) removes the shapes, their edges and
# the edges' labels; ("sub", [(regex, replacement)]) rewrites labels.
NO_ESTIMATE = ("sub", [(r",\s*ước tính", ""), (r",\s*bản ước tính", ""), (r"\s*/\s*xin bản ước tính", ""),
                       (r"\s*/\s*yêu cầu ước tính", ""), (r", kèm ảnh và khoảng chi phí", ", kèm ảnh dự án"),
                       (r"\(form, brief, chat, ước tính\)", "(form, brief, chat)")])
COPIES = [
    ("bfd", "BFD/bfd-1-tong-quan.drawio", [
        ("drop", ["2.6 "]),
        ("sub", [(r"^1\.6 ", "1.5 "), (r"^1\.7 ", "1.6 "), (r"^5\.", "4."), (r"^6\.", "5.")])]),
    ("business-flow", "business-flow/business-flow-1-tong-the-d3-studio.drawio", [NO_ESTIMATE]),
    ("uc-0-tong-quan", "Use case diagram/usecase-0-tong-quan.drawio", [("drop", ["UC10 "])]),
    ("uc-1-khach", "Use case diagram/usecase-1-khach.drawio", [("drop", ["UC10 "])]),
    ("uc-2-kts", "Use case diagram/usecase-2-kien-truc-su.drawio", []),
    ("uc-3-noi-dung", "Use case diagram/usecase-3-nv-noi-dung.drawio", []),
    ("uc-4-kinh-doanh", "Use case diagram/usecase-4-ban-hang.drawio", []),
    ("uc-5-quan-tri", "Use case diagram/usecase-5-quan-tri-he-thong.drawio", []),
    ("act-1-xuat-ban", "Activity diagram/activity-1-xuat-ban-du-an-QT01.drawio", []),
    ("act-2-khach-tiem-nang", "Activity diagram/act-2-xu-ly-khach-tiem-nang-QT02.drawio", [NO_ESTIMATE]),
    ("act-3-xu-huong", "Activity diagram/act-3-thu-thap-phan-tich-xu-huong-QT06.drawio", []),
    ("act-4-tro-ly", "Activity diagram/act-4-hoi-dap-tro-ly-va-chuyen-tiep.drawio", []),
    ("act-7-dong-y", "Activity diagram/act-7-dong-y-thu-thap-du-lieu.drawio", []),
    ("act-8-bo-suu-tap", "Activity diagram/act-8-luu-anh-va-gui-brief.drawio", []),
    ("dfd-0-1", "DFD/dfd-0-1-ngu-canh-va-muc-1-gon.drawio", [NO_ESTIMATE]),
    ("dfd-2-1-kham-pha", "DFD/dfd-2-1-kham-pha.drawio", []),
    ("dfd-2-2-tuong-tac", "DFD/dfd-2-2-tuong-tac.drawio", [("drop", ["2.4 Ước tính", "D8 "]), NO_ESTIMATE]),
    ("dfd-2-3-noi-dung", "DFD/dfd-2-3-quan-tri-noi-dung.drawio", []),
    ("dfd-2-4-khach-tiem-nang", "DFD/dfd-2-4-khach-tiem-nang.drawio", [NO_ESTIMATE]),
    ("dfd-2-5-xu-huong", "DFD/dfd-2-5-phan-tich-xu-huong.drawio", []),
    ("class-0-tong-quan", "Class diagram/class-0-tong-quan.drawio", []),
    ("class-2-taxonomy", "Class diagram/class-2-taxonomy.drawio", []),
    ("class-3-khach-hang", "Class diagram/class-3-khach-hang-va-ban-hang.drawio", []),
    ("class-4-hanh-vi", "Class diagram/class-4-hoi-thoai-va-hanh-vi.drawio", []),
    ("class-5-nguoi-dung", "Class diagram/class-5-nguoi-dung-va-phan-quyen.drawio", []),
    ("class-6-day-du", "Class diagram/class-6-day-du-thuoc-tinh.drawio", [("drop", ["+ khoang_gia"])]),
    ("seq-01-gan-nhan", "Sequence diagram/seq-1-gan-nhan-tu-dong.drawio", []),
    ("seq-02-tuong-tu", "Sequence diagram/seq-2-tim-khong-gian-tuong-tu.drawio", []),
    ("seq-03-tro-ly", "Sequence diagram/seq-3-hoi-dap-tro-ly-rag.drawio", [("sub", [
        (r"hết bao nhiêu\?", "nên chọn tông màu nào?"), (r", ý định hỏi giá", ", ý định"),
        (r"giá chỉ nêu khoảng đã duyệt", "không nêu giá")])]),
    ("seq-04-hanh-vi", "Sequence diagram/seq-4-ghi-nhan-hanh-vi.drawio", []),
    ("seq-05-lien-he", "Sequence diagram/seq-5-gui-form-lien-he.drawio", []),
    ("seq-06-duyet", "Sequence diagram/seq-6-duyet-va-xuat-ban.drawio", []),
    ("seq-07-brief", "Sequence diagram/seq-7-gui-bo-suu-tap-lam-brief.drawio", []),
    ("seq-08-tim-anh", "Sequence diagram/seq-8-tim-bang-anh-tai-len.drawio", []),
    ("seq-10-loc", "Sequence diagram/seq-10-loc-portfolio-va-xem-chi-tiet.drawio", []),
    ("seq-11-mo-ta", "Sequence diagram/seq-11-tim-bang-mo-ta-tu-nhien.drawio", []),
    ("seq-12-trac-nghiem", "Sequence diagram/seq-12-trac-nghiem-phong-cach.drawio", []),
    ("seq-13-luu-anh", "Sequence diagram/seq-13-luu-anh-va-dang-ky-giu-bo-suu-tap.drawio", []),
    ("seq-14-hotspot", "Sequence diagram/seq-14-gan-hotspot-mon-do.drawio", []),
    ("seq-15-taxonomy", "Sequence diagram/seq-15-quan-ly-taxonomy-gop-gia-tri.drawio", []),
    ("seq-16-tri-thuc", "Sequence diagram/seq-16-quan-ly-tri-thuc-tro-ly.drawio", [("sub", [
        (r"kèm khoảng giá đã duyệt", ""), (r"Giá chỉ được nêu sau khi được duyệt",
         "Mục nêu số tiền không bao giờ được trợ lý dùng"), (r"\[Mục có số liệu giá\]", "[Mục cần KTS trưởng duyệt]")])]),
    ("seq-18-bao-cao", "Sequence diagram/seq-18-bao-cao-dinh-ky-va-bang-dieu-khien.drawio", []),
    ("seq-19-tai-khoan", "Sequence diagram/seq-19-quan-ly-tai-khoan-va-phan-quyen.drawio", []),
]


def load(path: Path) -> ET.Element:
    """The file's <mxfile> with every page as plain XML (draw.io stores pages deflated + base64 by default)."""
    root = ET.parse(path).getroot()
    for d in root.iter("diagram"):
        if len(d) == 0 and (d.text or "").strip():
            raw = zlib.decompressobj(-15).decompress(base64.b64decode(d.text.strip()))
            d.text = None
            d.append(ET.fromstring(urllib.parse.unquote(raw.decode())))
    return root


def text(label: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", label.replace("&nbsp;", " "))).strip()


def cells(model: ET.Element):
    """(element, its mxCell) for every cell; an <object>/<UserObject> wraps its mxCell and carries the id/label."""
    root = model.find("root")
    for el in list(root):
        yield el, (el if el.tag == "mxCell" else el.find("mxCell"))


def drop(model: ET.Element, prefixes):
    root = model.find("root")
    gone = {el.get("id") for el, _ in cells(model)
            if any(text(el.get("value") or el.get("label") or "").startswith(p) for p in prefixes)}
    if not gone:
        raise SystemExit(f"nothing matched {prefixes}")
    while True:  # edges to a dropped shape, then the labels sitting on those edges
        more = {el.get("id") for el, c in cells(model) if el.get("id") not in gone and c is not None and
                (c.get("source") in gone or c.get("target") in gone or c.get("parent") in gone)}
        if not more:
            break
        gone |= more
    for el, _ in list(cells(model)):
        if el.get("id") in gone:
            root.remove(el)


def sub(model: ET.Element, rules):
    for el, _ in cells(model):
        attr = "value" if el.tag == "mxCell" else "label"
        if el.get(attr):
            v = el.get(attr)
            for pat, rep in rules:
                v = re.sub(pat, rep, v)
            el.set(attr, v)


def copy(name: str, rel: str, edits) -> None:
    doc = load(SRC / rel)
    for model in doc.iter("mxGraphModel"):
        for kind, arg in edits:
            (drop if kind == "drop" else sub)(model, arg)
    ET.ElementTree(doc).write(OUT_SRC / f"{name}.drawio", encoding="utf-8", xml_declaration=False)
    if name.startswith("dfd-2-"):  # the originals are one long strip; dfd2_relayout.py places them for a printed page
        out = str(OUT_SRC / f"{name}.drawio")
        subprocess.run([sys.executable, str(Path(__file__).with_name("dfd2_relayout.py")), out, out, name], check=True)


def export(src: Path) -> None:
    n = len(load(src).findall("diagram"))
    for i in range(n):
        out = FIG / (f"{src.stem}.png" if n == 1 else f"{src.stem}-{i + 1}.png")
        subprocess.run(["drawio", "-x", "-f", "png", "-s", "2", "-b", "12", "-p", str(i + 1), "-o", str(out), str(src),
                        "--no-sandbox"], check=True, capture_output=True, timeout=180)
        print("  ", out.name)


if __name__ == "__main__":
    only = set(sys.argv[sys.argv.index("--only") + 1:]) if "--only" in sys.argv else None
    OUT_SRC.mkdir(parents=True, exist_ok=True)
    for name, rel, edits in COPIES:
        if not only or name in only:
            copy(name, rel, edits)
    for src in sorted(OUT_SRC.glob("*.drawio")):
        if not only or src.stem in only:
            export(src)

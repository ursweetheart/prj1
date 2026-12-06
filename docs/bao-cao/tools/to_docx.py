#!/usr/bin/env python3
"""The LaTeX report as one Word file:  python3 tools/to_docx.py /path/to/pandoc   ->  Bao-cao-Project1-D3-Studio.docx

Pandoc can't read the report's own macros (\\chuong, \\hinh, \\tbhead, ...), so they are rewritten first, with chapter,
figure and table numbers computed here the way main.tex numbers them. The .docx is then finished by hand: A4 and the
report's margins, Times New Roman 13, bordered tables, landscape pages for \\hinhngang, page numbers, and Word fields for
the table of contents and the lists of figures and tables (Word fills them in when the file is opened)."""
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT = ROOT / "Bao-cao-Project1-D3-Studio.docx"
TEXT_W, TEXT_H = 16.0, 25.7    # cm: A4, margins left 3, right 2, top 2, bottom 2 (main.tex geometry)
LAND_W, LAND_H = 24.7, 17.0


# ── LaTeX → LaTeX that pandoc reads ──────────────────────────────────────────
def arg(s, i):
    """The balanced {...} at s[i] (spaces skipped) -> (content, index after it)."""
    while s[i] in " \t\n":
        i += 1
    assert s[i] == "{", s[i:i + 60]
    depth, j = 0, i
    while True:
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1


def opt(s, i):
    if s[i] == "[":
        k = s.index("]", i)
        return s[i + 1:k], k + 1
    return None, i


def fit(name, frac, max_w, max_h):
    w, h = Image.open(FIG / name).size
    return min(frac * max_w, max_h * w / h)


def frac_of(width):
    if not width:
        return 1.0
    m = re.match(r"\s*([\d.]*)\s*\\linewidth", width)
    assert m, width
    return float(m.group(1) or 1)


def mark(name):
    return f"\n\nZZ{name}ZZ\n\n"


def convert(body):
    verb = []
    body = re.sub(r"\\begin\{verbatim\}.*?\\end\{verbatim\}", lambda m: verb.append(m.group(0)) or f"ZZVERB{len(verb) - 1}ZZ",
                  body, flags=re.S)
    body = re.sub(r"(?<!\\)%.*", "", body)

    # title page: its bold lines, then its table
    tp = re.search(r"\\begin\{titlepage\}.*?\\end\{titlepage\}", body, re.S)
    lines = [re.sub(r"\s+", " ", x).strip() for x in re.findall(r"\\bfseries (.*?)\\par\}", tp.group(0), re.S)]
    *top, place = [p.strip() for x in lines for p in re.split(r"\\par|\\\\", x)]
    table = re.search(r"\\begin\{tabular\}.*?\\end\{tabular\}", tp.group(0), re.S).group(0)
    title = (mark("TITLE") + "\n\n".join(rf"\textbf{{{t}}}" for t in top[:1]) + "\n\n"
             + r"\includegraphics[width=4.2cm]{" + str(FIG / "logo-utc.png") + "}\n\n"
             + "\n\n".join(rf"\textbf{{{t}}}" for t in top[1:]) + mark("END") + table
             + mark("CENTER") + rf"\textbf{{{place}}}" + mark("END") + mark("PAGE"))
    body = body[:tp.start()] + title + body[tp.end():]

    # table of contents and lists of figures / tables become Word fields
    assert body.count(r"\makeatletter") == 1
    body = re.sub(r"\\makeatletter.*?\\makeatother", lambda m: (
        mark("PAGE") + mark("CENTER") + r"\textbf{MỤC LỤC}" + mark("END") + mark("TOC")
        + mark("PAGE") + mark("CENTER") + r"\textbf{DANH MỤC HÌNH ẢNH VÀ BẢNG BIỂU}" + mark("END")
        + r"\textbf{Danh mục hình ảnh}" + mark("LOF") + r"\textbf{Danh mục bảng biểu}" + mark("LOT")), body, flags=re.S)

    # the appendix defines \phuluc itself: drop the definition, numbering is done below
    body = re.sub(r"\\newcounter\{phuluc\}.*?#1\}\}", "", body, flags=re.S)
    n_small = body.count(r"{\bangnho")
    body = re.sub(r"\{\\bangnho\s*", "", body)
    assert body.count(r"\end{longtable}}") == n_small
    body = body.replace(r"\end{longtable}}", r"\end{longtable}")

    tok = re.compile(r"\\(chuong|muclon|section|subsection|mucnho|tieumuc|phuluc|hinhngang|hinh|clearpage)(?![a-zA-Z])"
                     r"|\\begin\{longtable\}|\\begin\{list\}")
    out, pos = [], 0
    chap = sec = sub = fig = tab = 0
    letter = None
    labels = {}

    def label_after(i, num):
        m = re.match(r"\s*\\label\{([^}]*)\}", body[i:])
        if m:
            labels[m.group(1)] = num
            return i + m.end()
        return i

    while m := tok.search(body, pos):
        out.append(body[pos:m.start()])
        i, name = m.end(), m.group(1)
        prefix = letter if letter else str(chap)
        if name == "chuong":
            t, i = arg(body, i)
            chap += 1
            sec = fig = tab = 0
            out.append(f"\n\n\\chapter*{{CHƯƠNG {chap}: {t}}}\n\n")
        elif name == "muclon":
            t, i = arg(body, i)
            if t == "PHỤ LỤC":
                letter = "@"
            out.append(f"\n\n\\chapter*{{{t}}}\n\n")
        elif name == "section":
            t, i = arg(body, i)
            sec += 1
            sub = 0
            out.append(f"\n\n\\section*{{{chap}.{sec}. {t}}}\n\n")
            i = label_after(i, f"{chap}.{sec}")
        elif name == "subsection":
            t, i = arg(body, i)
            sub += 1
            out.append(f"\n\n\\subsection*{{{chap}.{sec}.{sub}. {t}}}\n\n")
            i = label_after(i, f"{chap}.{sec}.{sub}")
        elif name == "mucnho":
            t, i = arg(body, i)
            out.append(f"\n\n\\section*{{{t}}}\n\n")
        elif name == "tieumuc":
            t, i = arg(body, i)
            out.append(f"\n\n\\textbf{{{t}}}\n\n")
        elif name == "phuluc":
            t, i = arg(body, i)
            letter = chr(ord(letter) + 1)
            fig = tab = 0
            out.append(f"\n\n\\section*{{Phụ lục {letter}. {t}}}\n\n")
        elif name in ("hinh", "hinhngang"):
            width, i = opt(body, i) if name == "hinh" else (None, i)
            f, i = arg(body, i)
            cap, i = arg(body, i)
            lab, i = arg(body, i)
            fig += 1
            labels[lab] = f"{prefix}.{fig}"
            land = name == "hinhngang"
            w = fit(f, frac_of(width), LAND_W if land else TEXT_W, (0.86 * LAND_H if land else 0.8 * TEXT_H) - 1.5)
            out.append((mark("LAND") if land else "\n\n")
                       + f"\\begin{{figure}}\n\\includegraphics[width={w:.2f}cm]{{{FIG / f}}}\n"
                       + f"\\caption{{Hình {labels[lab]}. {cap}}}\n\\end{{figure}}"
                       + (mark("LANDEND") if land else "\n\n"))
        elif name == "clearpage":
            out.append(mark("PAGE"))
        elif m.group(0) == r"\begin{longtable}":
            spec, i = arg(body, i)
            end = body.index(r"\end{longtable}", i)
            inner, i = body[i:end], end + len(r"\end{longtable}")
            cap = None
            if (c := re.match(r"\s*\\caption", inner)):
                cap, j = arg(inner, c.end())
                lm = re.match(r"\s*\\label\{([^}]*)\}\s*\\\\", inner[j:])
                tab += 1
                labels[lm.group(1)] = f"{prefix}.{tab}"
                inner = inner[j + lm.end():]
                cap = f"Bảng {prefix}.{tab}. {cap}"
            k = inner.index(r"\tbhead")
            head, k = arg(inner, k + len(r"\tbhead"))
            rows = re.sub(r"\\rowcolor\{[^}]*\}", "", inner[k:])
            spec = re.sub(r"([LC])\{([^}]*)\}", r"p{\2}", spec)
            tbl = f"\\begin{{tabular}}{{{spec}}}\n\\hline\n{head} \\\\\n\\hline\n{rows.strip()}\n\\end{{tabular}}"
            out.append("\n\n" + (f"\\begin{{table}}\n\\caption{{{cap}}}\n{tbl}\n\\end{{table}}" if cap else tbl) + "\n\n")
        elif m.group(0) == r"\begin{list}":
            _, i = arg(body, i)
            _, i = arg(body, i)
            end = body.index(r"\end{list}", i)
            items = [x.strip() for x in body[i:end].split(r"\item") if x.strip()]
            out.append("".join(f"\n\n[{n}] {x}" for n, x in enumerate(items, 1)) + "\n\n")
            i = end + len(r"\end{list}")
        pos = i
    out.append(body[pos:])
    body = "".join(out)

    body = re.sub(r"\\ref\{([^}]*)\}", lambda m: labels[m.group(1)], body)
    body = re.sub(r"\\hfill\s*\\begin\{tabular\}\{c\}(.*?)\\\\(.*?)\\end\{tabular\}",
                  lambda m: mark("RIGHT") + m.group(1).strip() + "\n\n" + m.group(2).strip() + mark("END"), body, flags=re.S)
    body = body.replace(r"\codesl", "/").replace(r"\codeus", r"\_").replace(r"\code{", r"\texttt{")
    for pat in (r"\\newcounter\{[^}]*\}", r"\\setcounter\{[^}]*\}\{[^}]*\}", r"\\v?space\*?\{[^}]*\}", r"\\addvspace\{[^}]*\}",
                r"\\noindent", r"\\(begin|end)\{footnotesize\}", r"\\pagenumbering\{[^}]*\}", r"\\phantomsection"):
        body = re.sub(pat, "", body)
    body = body.replace(r"\par", "\n\n")
    body = re.sub(r"ZZLANDENDZZ\s*ZZLANDZZ", "", body)              # adjacent landscape figures share one section
    body = re.sub(r"(ZZPAGEZZ\s*)+(?=\\chapter\*)", "", body)       # chapters start a page on their own
    body = re.sub(r"(ZZPAGEZZ\s*)+", "ZZPAGEZZ\n\n", body)
    body = re.sub(r"ZZVERB(\d+)ZZ", lambda m: verb[int(m.group(1))], body)
    return body


# ── the finished .docx ───────────────────────────────────────────────────────
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
TNR = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/>'
BLACK = '<w:color w:val="000000"/>'


def heading(sid, name, lvl, size, extra=""):
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/>'
            f'<w:next w:val="BodyText"/><w:uiPriority w:val="9"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/>{extra}'
            f'<w:spacing w:before="{240 if lvl else 0}" w:after="{240 if not lvl else 120}"/><w:ind w:firstLine="0"/>'
            f'<w:outlineLvl w:val="{lvl}"/></w:pPr><w:rPr>{TNR}<w:b/><w:bCs/>{BLACK}<w:sz w:val="{size}"/>'
            f'<w:szCs w:val="{size}"/></w:rPr></w:style>')


STYLES = {
    "BodyText": '<w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/>'
                '<w:qFormat/><w:pPr><w:spacing w:before="0" w:after="120" w:line="312" w:lineRule="auto"/>'
                '<w:ind w:firstLine="567"/><w:jc w:val="both"/></w:pPr></w:style>',
    "Compact": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Compact"><w:name w:val="Compact"/>'
               '<w:basedOn w:val="BodyText"/><w:qFormat/><w:pPr><w:spacing w:before="20" w:after="20" w:line="264" '
               'w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/></w:pPr><w:rPr><w:sz w:val="24"/>'
               '<w:szCs w:val="24"/></w:rPr></w:style>',
    "Heading1": heading("Heading1", "heading 1", 0, 36, '<w:pageBreakBefore/><w:jc w:val="center"/>'),
    "Heading2": heading("Heading2", "heading 2", 1, 32),
    "Heading3": heading("Heading3", "heading 3", 2, 28),
    "Caption": '<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/>'
               '<w:pPr><w:spacing w:before="60" w:after="200"/><w:jc w:val="center"/></w:pPr><w:rPr><w:sz w:val="24"/>'
               '<w:szCs w:val="24"/></w:rPr></w:style>',
    "TableCaption": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="TableCaption"><w:name w:val="Table Caption"/>'
                    '<w:basedOn w:val="Caption"/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/></w:pPr></w:style>',
    "Figure": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Figure"><w:name w:val="Figure"/>'
              '<w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:before="120" w:after="0"/></w:pPr></w:style>',
    "Table": '<w:style w:type="table" w:default="1" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/>'
             '<w:qFormat/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblBorders>'
             + "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                       for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
             + '</w:tblBorders><w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
             '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
             '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:shd w:val="clear" w:color="auto" '
             'w:fill="D9E2F3"/></w:tcPr></w:tblStylePr></w:style>',
    "VerbatimChar": '<w:style w:type="character" w:customStyle="1" w:styleId="VerbatimChar"><w:name w:val="Verbatim Char"/>'
                    '<w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/><w:sz w:val="22"/>'
                    '</w:rPr></w:style>',
    "SourceCode": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="SourceCode"><w:name w:val="Source Code"/>'
                  '<w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                  '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/></w:pPr><w:rPr><w:rFonts w:ascii="Courier New" '
                  'w:hAnsi="Courier New" w:cs="Courier New"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>',
    "Hyperlink": '<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/><w:rPr>'
                 '<w:color w:val="1F4E79"/></w:rPr></w:style>',
}


def reference_doc(pandoc, path):
    data = subprocess.run([pandoc, "--print-default-data-file", "reference.docx"], capture_output=True, check=True).stdout
    path.write_bytes(data)
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    s = files["word/styles.xml"].decode()
    s = re.sub(r"<w:rPrDefault>.*?</w:rPrDefault>", f'<w:rPrDefault><w:rPr>{TNR}<w:sz w:val="26"/><w:szCs w:val="26"/>'
               '<w:lang w:val="vi-VN" w:eastAsia="vi-VN" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>', s, flags=re.S)
    s = re.sub(r"<w:pPrDefault>.*?</w:pPrDefault>",
               '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="312" w:lineRule="auto"/></w:pPr></w:pPrDefault>', s, flags=re.S)
    for sid, xml in STYLES.items():
        pat = r'<w:style [^>]*w:styleId="%s".*?</w:style>' % sid
        s = re.sub(pat, lambda _: xml, s, flags=re.S) if re.search(pat, s, re.S) else s.replace("</w:styles>", xml + "</w:styles>")
    files["word/styles.xml"] = s.encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)


def sect(land, first=False):
    w, h = (16838, 11906) if land else (11906, 16838)
    return (f'<w:sectPr><w:footerReference w:type="default" r:id="rIdPageNo"/><w:pgSz w:w="{w}" w:h="{h}"'
            + (' w:orient="landscape"' if land else "") + '/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" '
            'w:left="1701" w:header="567" w:footer="567" w:gutter="0"/>' + ("<w:titlePg/>" if first else "") + "</w:sectPr>")


def field(instr, hint):
    return ('<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> '
            + instr + ' </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>' + hint
            + '</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')


HINT = "(Word tự điền khi mở file; nếu trống: nhấn chuột phải vào đây, chọn Update Field)"


def finish(path):
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    doc = files["word/document.xml"].decode()
    mode, first = None, [True]

    def para(m):
        nonlocal mode
        p = m.group(0)
        text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)).strip()
        if (k := re.fullmatch(r"ZZ([A-Z]+)ZZ", text)):
            k = k.group(1)
            if k in ("TITLE", "CENTER", "RIGHT"):
                mode = k
            elif k == "END":
                mode = None
            elif k == "PAGE":
                return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
            elif k == "TOC":
                return field(r'TOC \o "1-3" \h \z \u', HINT)
            elif k == "LOF":
                return field(r'TOC \h \z \t "Image Caption,1"', HINT)
            elif k == "LOT":
                return field(r'TOC \h \z \t "Table Caption,1"', HINT)
            elif k in ("LAND", "LANDEND"):
                s = sect(k == "LANDEND", first[0] and k == "LAND")
                first[0] = False
                return f"<w:p><w:pPr>{s}</w:pPr></w:p>"
            else:
                raise ValueError(k)
            return ""
        if mode:
            jc = '<w:jc w:val="%s"/>' % ("right" if mode == "RIGHT" else "center")
            p = re.sub(r"<w:pPr>(.*?)</w:pPr>", lambda q: "<w:pPr>" + re.sub(r"<w:ind [^>]*/>|<w:jc [^>]*/>", "", q.group(1))
                       + '<w:ind w:firstLine="0"/>' + jc + "</w:pPr>", p, count=1, flags=re.S) if "<w:pPr>" in p \
                else p.replace("<w:p>", f'<w:p><w:pPr><w:ind w:firstLine="0"/>{jc}</w:pPr>', 1)
            if mode == "TITLE":
                p = p.replace("<w:rPr>", '<w:rPr><w:sz w:val="36"/><w:szCs w:val="36"/>').replace(
                    "<w:r>", '<w:r><w:rPr><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr>')
                p = re.sub(r"(<w:rPr><w:sz w:val=\"36\"/><w:szCs w:val=\"36\"/></w:rPr>)<w:rPr>", "<w:rPr>", p)
        return p

    doc = re.sub(r"<w:p>.*?</w:p>|<w:p/>", para, doc, flags=re.S)
    assert "ZZ" not in re.sub(r"<[^>]+>", "", doc), "a marker survived"
    tail = sect(False, first[0])
    doc = re.sub(r"<w:sectPr\b(?:[^>]*/>|(?:(?!<w:sectPr).)*?</w:sectPr>)(?=\s*</w:body>)", lambda _: tail, doc, flags=re.S)
    assert tail in doc
    files["word/document.xml"] = doc.encode()

    files["word/footer1.xml"] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {W}><w:p><w:pPr>'
                                 '<w:jc w:val="center"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r>'
                                 '<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar '
                                 'w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar '
                                 'w:fldCharType="end"/></w:r></w:p></w:ftr>').encode()
    rels = files["word/_rels/document.xml.rels"].decode()
    files["word/_rels/document.xml.rels"] = rels.replace("</Relationships>", '<Relationship Id="rIdPageNo" Type="http://'
        'schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>').encode()
    ct = files["[Content_Types].xml"].decode()
    files["[Content_Types].xml"] = ct.replace("</Types>", '<Override PartName="/word/footer1.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>').encode()
    st = files["word/settings.xml"].decode()
    files["word/settings.xml"] = re.sub(r"(<w:settings[^>]*>)", r'\1<w:updateFields w:val="true"/>', st, count=1).encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)


def main(pandoc):
    src = (ROOT / "main.tex").read_text()
    body = src[src.index(r"\begin{document}") + len(r"\begin{document}"):src.index(r"\end{document}")]
    body = re.sub(r"\\input\{([^}]*)\}", lambda m: (ROOT / (m.group(1) + ".tex")).read_text(), body)
    tex = "\\documentclass{report}\n\\begin{document}\n" + convert(body) + "\n\\end{document}\n"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "in.tex").write_text(tex)
        reference_doc(pandoc, tmp / "ref.docx")
        r = subprocess.run([pandoc, str(tmp / "in.tex"), "-f", "latex", "-t", "docx", "--reference-doc", str(tmp / "ref.docx"),
                            "--top-level-division=chapter", "-o", str(OUT)], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        if r.stderr.strip():
            print(r.stderr.strip())
    finish(OUT)
    print(OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pandoc")

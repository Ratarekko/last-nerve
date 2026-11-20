"""Збирає Word-версію GDD з README.md.

Запуск: python tools/gdd_docx.py
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX = os.path.join(ROOT, "На нервах — Game Design Document.docx")
WORK = tempfile.mkdtemp(prefix="gdd_")
TPL = os.path.join(WORK, "template")
OUT_DIR = os.path.join(WORK, "out")
OUT_DOCX = os.path.join(WORK, "gdd.docx")
CYCLE_PNG = os.path.join(WORK, "cycle.png")
with zipfile.ZipFile(DOCX) as z:
    z.extractall(TPL)
subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gdd_cycle.py"), CYCLE_PNG], check=True)
GANTT_PNG = os.path.join(WORK, "gantt.png")
subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gdd_gantt.py"), GANTT_PNG], check=True)
TEXT_W = 9360            # ширина тексту в DXA (Letter 12240 − поля 2×1440)
EMU_W = 5943600          # 6,5″ у EMU

md = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read().split("\n")

rels = []                # (rId, type, target, external)
nums = []                # нові нумеровані списки: numId
images = []              # (rId, файл у media, джерело)
body = []
next_rid = [100]
next_num = [100]
pic_id = [1]


def rid():
    next_rid[0] += 1
    return f"rId{next_rid[0]}"


def link_rel(url):
    for r in rels:
        if r[2] == url:
            return r[0]
    r = rid()
    rels.append((r, "hyperlink", url, True))
    return r


INLINE = re.compile(r"\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)|(?<!\*)\*([^*]+)\*(?!\*)")


def run(t, bold=False, italic=False, code=False):
    if not t:
        return ""
    pr = ""
    if code:
        pr += '<w:rStyle w:val="CodeChar"/>'
    if bold:
        pr += "<w:b/><w:bCs/>"
    if italic:
        pr += "<w:i/><w:iCs/>"
    pr = f"<w:rPr>{pr}</w:rPr>" if pr else ""
    return f'<w:r>{pr}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'


def inline(t, bold=False, italic=False):
    out, pos = [], 0
    for m in INLINE.finditer(t):
        out.append(run(t[pos:m.start()], bold, italic))
        if m.group(1) is not None:
            out.append(inline(m.group(1), True, italic))
        elif m.group(2) is not None:
            out.append(run(m.group(2), bold, italic, code=True))
        elif m.group(3) is not None:
            label, url = m.group(3), m.group(4)
            if url.startswith("http"):
                out.append(f'<w:hyperlink r:id="{link_rel(url)}" w:history="1">'
                           f'<w:r><w:rPr><w:rStyle w:val="a6"/></w:rPr><w:t xml:space="preserve">{escape(label.strip("`"))}</w:t></w:r></w:hyperlink>')
            else:   # файл репозиторію чи якір – просто текст
                out.append(inline(label, bold, italic))
        else:
            out.append(run(m.group(5), bold, True))
        pos = m.end()
    out.append(run(t[pos:], bold, italic))
    return "".join(out)


def para(content, style=None, num=None, ilvl=0, extra_ppr=""):
    ppr = ""
    if style:
        ppr += f'<w:pStyle w:val="{style}"/>'
    if num is not None:
        ppr += f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="{num}"/></w:numPr>'
    ppr += extra_ppr
    return f"<w:p><w:pPr>{ppr}</w:pPr>{content}</w:p>"


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def image(path, descr):
    r = rid()
    name = f"image{len(images) + 1}.png"
    images.append((r, name, path))
    w, h = png_size(path)
    cx = EMU_W
    cy = int(cx * h / w)
    i = pic_id[0]
    pic_id[0] += 1
    d = escape(descr)
    return ('<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{i}" name="{name}" descr="{d}"/>'
            '<wp:cNvGraphicFramePr/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{i}" name="{name}" descr="{d}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{r}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
            '</wp:inline></w:drawing></w:r></w:p>')


def code_block(lines):
    runs = []
    rpr = '<w:rPr><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>' if max(map(len, lines)) > 78 else ""
    for i, ln in enumerate(lines):
        br = "<w:br/>" if i else ""
        runs.append(f'<w:r>{rpr}{br}<w:t xml:space="preserve">{escape(ln)}</w:t></w:r>')
    return para("".join(runs), "Code")


def split_row(line):
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def table(rows):
    header, data = rows[0], rows[2:]
    n = len(header)
    # ширини колонок – за довжиною вмісту, з мінімумом
    lens = [max(len(re.sub(r"\*\*|`", "", r[k])) if k < len(r) else 0 for r in [header] + data) for k in range(n)]
    longest_word = [max((len(w) for r in [header] + data if k < len(r) for w in re.sub(r"\*\*|`", "", r[k]).split()), default=4)
                    for k in range(n)]
    lens = [min(max(L, 6, int(wd * 1.6)), 60) for L, wd in zip(lens, longest_word)]
    tot = sum(lens)
    widths = [int(TEXT_W * L / tot) for L in lens]
    widths[-1] += TEXT_W - sum(widths)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    out = ['<w:tbl><w:tblPr><w:tblStyle w:val="a9"/><w:tblW w:w="0" w:type="auto"/><w:tblLayout w:type="fixed"/>'
           '<w:tblLook w:val="0420" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
           f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
    for ri, r in enumerate([header] + data):
        r = (r + [""] * n)[:n]
        tr = "<w:tr>" + ("<w:trPr><w:tblHeader/></w:trPr>" if ri == 0 else "")
        for k, c in enumerate(r):
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>' if ri == 0 else ""
            tr += (f'<w:tc><w:tcPr><w:tcW w:w="{widths[k]}" w:type="dxa"/>{shd}</w:tcPr>'
                   f'{para(inline(c, bold=(ri == 0)))}</w:tc>')
        out.append(tr + "</w:tr>")
    out.append("</w:tbl>")
    out.append(para(""))   # відступ після таблиці
    return "".join(out)


def new_numbered():
    next_num[0] += 1
    nums.append(next_num[0])
    return next_num[0]


i = 0
mermaid_n = 0
in_toc = False
numbered = None
while i < len(md):
    line = md[i]
    st = line.strip()
    if st.startswith("```"):
        lang = st[3:].strip()
        j = i + 1
        block = []
        while not md[j].strip().startswith("```"):
            block.append(md[j])
            j += 1
        i = j + 1
        if lang == "mermaid":
            mermaid_n += 1
            if "gantt" in block[0]:
                body.append(image(GANTT_PNG, "план розробки"))
            else:
                body.append(image(CYCLE_PNG, "ігровий цикл · 4 глави"))
        else:
            body.append(code_block(block))
        numbered = None
        continue
    if st.startswith("## "):
        in_toc = st == "## Зміст"
        numbered = None
        if not in_toc:
            body.append(para(inline(st[3:]), "2"))
        i += 1
        continue
    if in_toc:
        i += 1
        continue
    if st.startswith("# "):
        body.append(para(run("На нервах — Game Design Document"), "1"))
    elif st.startswith("### "):
        body.append(para(inline(st[4:]), "3"))
        numbered = None
    elif st.startswith("|") and i + 1 < len(md) and re.match(r"^\|\s*-", md[i + 1].strip()):
        rows = []
        while i < len(md) and md[i].strip().startswith("|"):
            rows.append(split_row(md[i]))
            i += 1
        body.append(table(rows))
        numbered = None
        continue
    elif st.startswith("!["):
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", st)
        body.append(image(os.path.join(ROOT, m.group(2)), m.group(1)))
    elif st.startswith("> "):
        body.append(para(inline(st[2:], italic=True)))
    elif st == "---" or not st:
        if not st and numbered is not None and not (i + 1 < len(md) and re.match(r"^\d+\. ", md[i + 1].strip())):
            numbered = None
    elif re.match(r"^\s*[-*] ", line):
        lvl = 1 if line.startswith("  ") else 0
        t = re.sub(r"^\s*[-*] ", "", line)
        if t.startswith("[x] "):
            t = "☑ " + t[4:]
        elif t.startswith("[ ] "):
            t = "☐ " + t[4:]
        body.append(para(inline(t), "a5", 1, lvl))
    elif re.match(r"^\d+\. ", st):
        if numbered is None:
            numbered = new_numbered()
        body.append(para(inline(re.sub(r"^\d+\. ", "", st)), "a5", numbered))
    else:
        body.append(para(inline(st)))
    i += 1

if os.path.exists(OUT_DIR):
    shutil.rmtree(OUT_DIR)
shutil.copytree(TPL, OUT_DIR)
doc_path = os.path.join(OUT_DIR, "word", "document.xml")
old = open(doc_path, encoding="utf-8").read()
head = old[:old.index("<w:body>") + len("<w:body>")]
sect = re.search(r"<w:sectPr.*?</w:sectPr>", old, re.S).group(0)
open(doc_path, "w", encoding="utf-8").write(head + "".join(body) + sect + "</w:body></w:document>")

media = os.path.join(OUT_DIR, "word", "media")
shutil.rmtree(media)
os.makedirs(media)
for r, name, src in images:
    shutil.copyfile(src, os.path.join(media, name))

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
base = ['<Relationship Id="rId1" Type="%s/numbering" Target="numbering.xml"/>' % R,
        '<Relationship Id="rId2" Type="%s/styles" Target="styles.xml"/>' % R,
        '<Relationship Id="rId3" Type="%s/settings" Target="settings.xml"/>' % R,
        '<Relationship Id="rId4" Type="%s/webSettings" Target="webSettings.xml"/>' % R,
        '<Relationship Id="rId12" Type="%s/fontTable" Target="fontTable.xml"/>' % R,
        '<Relationship Id="rId13" Type="%s/theme" Target="theme/theme1.xml"/>' % R]
for r, kind, target, ext in rels:
    base.append(f'<Relationship Id="{r}" Type="{R}/hyperlink" Target="{escape(target)}" TargetMode="External"/>')
for r, name, _ in images:
    base.append(f'<Relationship Id="{r}" Type="{R}/image" Target="media/{name}"/>')
open(os.path.join(OUT_DIR, "word", "_rels", "document.xml.rels"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(base) + "</Relationships>")

# нумеровані списки: кожен починається з 1
num_path = os.path.join(OUT_DIR, "word", "numbering.xml")
num = open(num_path, encoding="utf-8").read()
extra = "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0">'
                f'<w:startOverride w:val="1"/></w:lvlOverride></w:num>' for n in nums)
num = num.replace("</w:numbering>", extra + "</w:numbering>")
open(num_path, "w", encoding="utf-8").write(num)

# прибрати застарілу мініатюру першої сторінки
thumb = os.path.join(OUT_DIR, "docProps", "thumbnail.emf")
if os.path.exists(thumb):
    os.remove(thumb)
rr = os.path.join(OUT_DIR, "_rels", ".rels")
s = open(rr, encoding="utf-8").read()
s = re.sub(r'<Relationship [^>]*Target="docProps/thumbnail.emf"/>', "", s)
open(rr, "w", encoding="utf-8").write(s)
ct = os.path.join(OUT_DIR, "[Content_Types].xml")
s = open(ct, encoding="utf-8").read()
if 'Extension="png"' not in s:
    s = s.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
s = re.sub(r'<Override PartName="/docProps/thumbnail.emf"[^>]*/>', "", s)
open(ct, "w", encoding="utf-8").write(s)

core = os.path.join(OUT_DIR, "docProps", "core.xml")
s = open(core, encoding="utf-8").read()
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
s = re.sub(r"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)", rf"\g<1>{now}\g<2>", s)
s = re.sub(r"<dc:title>[^<]*</dc:title>", "<dc:title>На нервах — Game Design Document</dc:title>", s)
open(core, "w", encoding="utf-8").write(s)

# zip без записів-тек
if os.path.exists(OUT_DOCX):
    os.remove(OUT_DOCX)
with zipfile.ZipFile(OUT_DOCX, "w", zipfile.ZIP_DEFLATED) as z:
    ct_path = os.path.join(OUT_DIR, "[Content_Types].xml")
    z.write(ct_path, "[Content_Types].xml")
    for d, _, files in os.walk(OUT_DIR):
        for f in files:
            full = os.path.join(d, f)
            arc = os.path.relpath(full, OUT_DIR).replace(os.sep, "/")
            if arc != "[Content_Types].xml":
                z.write(full, arc)
print("paragraphs", len(body), "images", len(images), "links", len(rels), "numbered lists", len(nums))
shutil.copyfile(OUT_DOCX, DOCX)
shutil.rmtree(WORK, ignore_errors=True)
print("Оновлено:", DOCX)

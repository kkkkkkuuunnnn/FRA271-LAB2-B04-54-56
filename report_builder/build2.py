# -*- coding: utf-8 -*-
# FRA271 Lab 2 report builder v2 (format ตาม Lab Instruction หน้า 1)
#  - TH Sarabun New, ระยะบรรทัด 1.0, Thai Distributed, ย่อหน้าเว้น 1 Tab
#  - ข้อความในตาราง/คำบรรยายภาพ ขนาด 14, สมการเป็น Word Equation (OMML) ขนาด 12
#  - โปรแกรมอธิบายในภาคผนวก, เลขหน้าขวาล่าง (มาจาก footer ของ template)
import re, sys, os, shutil, struct
sys.path.insert(0, os.path.dirname(__file__))
import content2 as C

TPL, OUT = sys.argv[1], sys.argv[2]
if os.path.exists(OUT):
    shutil.rmtree(OUT)
shutil.copytree(TPL, OUT)
docp = os.path.join(OUT, 'word', 'document.xml')
nump = os.path.join(OUT, 'word', 'numbering.xml')
relp = os.path.join(OUT, 'word', '_rels', 'document.xml.rels')
ctp = os.path.join(OUT, '[Content_Types].xml')
doc = open(docp, encoding='utf8').read()
numx = open(nump, encoding='utf8').read()
rels = open(relp, encoding='utf8').read()
cts = open(ctp, encoding='utf8').read()

TEXT_W = 11906 - 1080 - 1080   # 9746 dxa (Moderate margins)
EMU_PER_CM = 360000

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def has_thai(s):
    return any('฀' <= c <= '๿' for c in s)

def run(t, b=False, sz=None, va=None, font=None, i=False, color=None):
    rp = ''
    if font:
        rp += f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
    if b: rp += '<w:b/><w:bCs/>'
    if i: rp += '<w:i/><w:iCs/>'
    if color: rp += f'<w:color w:val="{color}"/>'
    if sz: rp += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    if va: rp += f'<w:vertAlign w:val="{va}"/>'
    if has_thai(t): rp += '<w:cs/>'
    return f'<w:r><w:rPr>{rp}</w:rPr><w:t xml:space="preserve">{esc(t)}</w:t></w:r>'

TOK = re.compile(r'(\*\*.+?\*\*|_\{[^}]*\}|\^\{[^}]*\})')
def rich(text, b=False, sz=None, i=False, color=None):
    out = []
    for part in TOK.split(text):
        if not part:
            continue
        if part.startswith('**'):
            out.append(rich(part[2:-2], True, sz, i, color))
        elif part.startswith('_{'):
            out.append(run(part[2:-1], b, sz, 'subscript', i=i, color=color))
        elif part.startswith('^{'):
            out.append(run(part[2:-1], b, sz, 'superscript', i=i, color=color))
        else:
            out.append(run(part, b, sz, i=i, color=color))
    return ''.join(out)

# ---------------- OMML (Word Equation) ----------------
EQ_SZ = 24   # 12 pt
def m_r(t):
    if not t:
        return ''
    sty = '<m:rPr><m:nor/></m:rPr>' if has_thai(t) else ''
    return (f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>'
            f'<w:sz w:val="{EQ_SZ}"/><w:szCs w:val="{EQ_SZ}"/></w:rPr><m:t xml:space="preserve">{esc(t)}</m:t></m:r>')

def m_ctrl():
    return f'<m:ctrlPr><w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/><w:i/><w:sz w:val="{EQ_SZ}"/><w:szCs w:val="{EQ_SZ}"/></w:rPr></m:ctrlPr>'

def grp(s, i):
    """read {...} group starting at s[i]=='{' -> (content, next index)"""
    assert s[i] == '{', (s, i)
    d = 0
    for j in range(i, len(s)):
        if s[j] == '{': d += 1
        elif s[j] == '}':
            d -= 1
            if d == 0:
                return s[i + 1:j], j + 1
    raise ValueError(s)

def omml(s):
    """mini-TeX: \\frac{a}{b}, \\sqrt{x}, base_{sub}, base^{sup}, base_{a}^{b}"""
    out, buf, i = [], '', 0
    def flush_base():
        nonlocal buf
        # base = last token (letters/digits/greek/) of buf
        m = re.search(r'([A-Za-zͰ-Ͽωτθαη]+|\)|\d+)$', buf)
        if m:
            base = buf[m.start():]
            out.append(m_r(buf[:m.start()]))
        else:
            base = ''
            out.append(m_r(buf))
        buf = ''
        return base
    while i < len(s):
        c = s[i]
        if s.startswith('\\frac', i):
            out.append(m_r(buf)); buf = ''
            a, i = grp(s, i + 5); b, i = grp(s, i)
            out.append(f'<m:f><m:fPr>{m_ctrl()}</m:fPr><m:num>{omml(a)}</m:num><m:den>{omml(b)}</m:den></m:f>')
        elif s.startswith('\\sqrt', i):
            out.append(m_r(buf)); buf = ''
            a, i = grp(s, i + 5)
            out.append(f'<m:rad><m:radPr><m:degHide m:val="1"/>{m_ctrl()}</m:radPr><m:deg/><m:e>{omml(a)}</m:e></m:rad>')
        elif c in '_^' and i + 1 < len(s) and s[i + 1] == '{':
            base = flush_base()
            a, i = grp(s, i + 1)
            if c == '_' and i < len(s) - 1 and s[i] == '^' and s[i + 1] == '{':
                b, i = grp(s, i + 1)
                out.append(f'<m:sSubSup><m:sSubSupPr>{m_ctrl()}</m:sSubSupPr><m:e>{m_r(base)}</m:e>'
                           f'<m:sub>{omml(a)}</m:sub><m:sup>{omml(b)}</m:sup></m:sSubSup>')
            elif c == '_':
                out.append(f'<m:sSub><m:sSubPr>{m_ctrl()}</m:sSubPr><m:e>{m_r(base)}</m:e><m:sub>{omml(a)}</m:sub></m:sSub>')
            else:
                out.append(f'<m:sSup><m:sSupPr>{m_ctrl()}</m:sSupPr><m:e>{m_r(base)}</m:e><m:sup>{omml(a)}</m:sup></m:sSup>')
        else:
            buf += c; i += 1
    out.append(m_r(buf))
    return ''.join(out)

def eq_para(s):
    parts = [p.strip() for p in s.split(';;')]
    inner = ''
    for k, p in enumerate(parts):
        if k: inner += m_r('          ')
        inner += omml(p)
    return (f'<w:p><w:pPr><w:spacing w:before="60" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>'
            f'<m:oMathPara><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr><m:oMath>{inner}</m:oMath></m:oMathPara></w:p>')

# ---------------- images ----------------
img_id = [900]
def png_size(path):
    with open(path, 'rb') as f:
        h = f.read(24)
    return struct.unpack('>II', h[16:24])

def add_image(path, width_cm):
    img_id[0] += 1
    n = img_id[0]
    name = f'rimg{n}.png'
    shutil.copy(path, os.path.join(OUT, 'word', 'media', name))
    rid = f'rIdImg{n}'
    global rels
    rels = rels.replace('</Relationships>',
                        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/></Relationships>')
    w, h = png_size(path)
    cx = int(width_cm * EMU_PER_CM); cy = int(cx * h / w)
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{n}" name="Picture {n}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{n}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

SP0 = '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/>'
SP240 = '<w:spacing w:before="240" w:after="0" w:line="240" w:lineRule="auto"/>'
def P(ppr, runs):
    return f'<w:p><w:pPr>{ppr}</w:pPr>{runs}</w:p>'

next_num = [max(map(int, re.findall(r'<w:num w:numId="(\d+)"', numx))) + 1]
new_nums = []
def new_num(abs_id):
    nid = next_num[0]; next_num[0] += 1
    new_nums.append(f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{abs_id}"/>'
                    f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')
    return nid

counters = {'table': 0, 'fig': 0}
body = []
CAP = 28   # 14 pt

def emit(block):
    k = block[0]
    if k in ('lab', 'appendix'):
        pb = '' if block[1].startswith('1.') else '<w:pageBreakBefore/>'
        body.append(P(f'<w:keepNext/>{pb}{SP0}<w:jc w:val="center"/>', rich(block[1], b=True, sz=36)))
    elif k == 'exp':
        body.append(P(f'<w:keepNext/>{SP240}<w:jc w:val="thaiDistribute"/>', rich(block[1], b=True)))
    elif k == 'sec':
        body.append(P(f'<w:keepNext/>{SP240}<w:jc w:val="thaiDistribute"/>', rich(block[1], b=True)))
    elif k == 'sub':
        body.append(P(f'<w:keepNext/><w:spacing w:before="120" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="thaiDistribute"/>',
                      rich(block[1], b=True)))
    elif k == 'p':
        body.append(P(f'{SP0}<w:ind w:firstLine="720"/><w:jc w:val="thaiDistribute"/>', rich(block[1])))
    elif k == 'ol':
        nid = new_num(15)
        for it in block[1]:
            body.append(P(f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{nid}"/></w:numPr>{SP0}'
                          f'<w:ind w:left="720" w:hanging="360"/><w:jc w:val="thaiDistribute"/>', rich(it)))
    elif k == 'ul':
        for it in block[1]:
            body.append(P(f'<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="49"/></w:numPr>{SP0}'
                          '<w:ind w:left="720" w:hanging="360"/><w:jc w:val="thaiDistribute"/>', rich(it)))
    elif k == 'vars':
        body.append(P(f'<w:keepNext/>{SP240}', rich('ตัวแปร', b=True)))
        nid = new_num(50)
        for label, items in zip(["ตัวแปรต้น:", "ตัวแปรตาม:", "ตัวแปรควบคุม:"], block[1:]):
            body.append(P(f'<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{nid}"/></w:numPr>{SP0}'
                          '<w:ind w:left="720" w:hanging="360"/><w:jc w:val="thaiDistribute"/>', rich(label, b=True) + rich(' ' + ', '.join(items))))
    elif k == 'eq':
        body.append(eq_para(block[1]))
    elif k == 'code':
        lines = block[1].split('\n')
        for n, ln in enumerate(lines):
            before = 60 if n == 0 else 0
            after = 60 if n == len(lines) - 1 else 0
            segs = [seg for seg in re.split(r'([฀-๿][฀-๿ ]*)', ln) if seg] or [' ']
            body.append(P(f'<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
                          f'<w:spacing w:before="{before}" w:after="{after}" w:line="240" w:lineRule="auto"/>'
                          '<w:ind w:left="360" w:right="360"/>',
                          ''.join(run(seg, sz=26 if has_thai(seg) else 18, font=None if has_thai(seg) else 'Consolas') for seg in segs)))
    elif k == 'link':
        body.append(P(SP0, run(block[1])))
    elif k == 'fig':
        # ('fig', caption, path_or_None, width_cm_or_height_cm)
        counters['fig'] += 1
        cap, path = block[1], block[2] if len(block) > 2 else None
        if path:
            body.append(P('<w:keepNext/><w:spacing w:before="120" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
                          add_image(path, block[3])))
        else:
            hcm = block[3] if len(block) > 3 else 5.0
            hdxa = int(hcm / 2.54 * 1440)
            body.append(f'<w:tbl><w:tblPr><w:tblW w:w="6800" w:type="dxa"/><w:jc w:val="center"/>'
                        f'<w:tblBorders><w:top w:val="dashed" w:sz="4" w:color="A6A6A6"/><w:left w:val="dashed" w:sz="4" w:color="A6A6A6"/>'
                        f'<w:bottom w:val="dashed" w:sz="4" w:color="A6A6A6"/><w:right w:val="dashed" w:sz="4" w:color="A6A6A6"/></w:tblBorders>'
                        f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="6800"/></w:tblGrid>'
                        f'<w:tr><w:trPr><w:cantSplit/><w:trHeight w:val="{hdxa}" w:hRule="exact"/></w:trPr>'
                        f'<w:tc><w:tcPr><w:tcW w:w="6800" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                        f'<w:p><w:pPr><w:keepNext/>{SP0}<w:jc w:val="center"/></w:pPr>{run("[แทรกภาพ]", color="808080", sz=CAP)}</w:p></w:tc></w:tr></w:tbl>')
        body.append(P('<w:spacing w:before="60" w:after="120" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
                      run(f"ภาพที่ {counters['fig']} ", b=True, sz=CAP) + rich(cap, sz=CAP)))
    elif k == 'table':
        counters['table'] += 1
        _, cap, props, rows = block
        tot = sum(props)
        widths = [int(TEXT_W * p / tot) for p in props]
        widths[-1] = TEXT_W - sum(widths[:-1])
        body.append(P('<w:keepNext/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
                      run(f"ตารางที่ {counters['table']} ", b=True, sz=CAP) + rich(cap, sz=CAP)))
        grid = ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        trs = []
        for ri, row in enumerate(rows):
            tcs = []
            for ci, cell in enumerate(row):
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="E7E6E6"/>' if ri == 0 else ''
                jc = 'center' if (ri == 0 or ci > 0) else 'left'
                tcs.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[ci]}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
                           f'<w:p><w:pPr>{"<w:keepNext/>" if ri < len(rows) - 1 else ""}{SP0}<w:jc w:val="{jc}"/></w:pPr>{rich(cell, b=(ri == 0), sz=CAP)}</w:p></w:tc>')
            trpr = '<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' if ri == 0 else '<w:trPr><w:cantSplit/></w:trPr>'
            trs.append(f'<w:tr>{trpr}{"".join(tcs)}</w:tr>')
        body.append(f'<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="{TEXT_W}" w:type="dxa"/>'
                    f'<w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
                    f'<w:tblCellMar><w:left w:w="60" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar>'
                    f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
                    f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
        body.append(P(SP0, ''))
    elif k == 'marker':   # hidden bookmark-ish marker paragraph for page counting (zero height text)
        body.append(P(f'{SP0}', run(block[1], sz=2, color='FFFFFF')))
    else:
        raise ValueError(k)

for b_ in C.ALL:
    emit(b_)

# ---------------- splice into template ----------------
bstart = doc.index('<w:body>') + len('<w:body>')
sect = doc.index('<w:sectPr', bstart)
paras = re.findall(r'<w:p [^>]*?(?:/>|>.*?</w:p>)', doc[bstart:sect], flags=re.S)
head = paras[:14]
head[2] = re.sub(r'(<w:p [^>]*>.*?</w:pPr>).*</w:p>', lambda m: m.group(1) + run('LAB 2: ACTUATORS', b=True) + '</w:p>',
                 head[2], flags=re.S)
for idx, nm in zip((4, 5, 6), C.NAMES):
    pp = re.search(r'(<w:p [^>]*>.*?</w:pPr>)', head[idx], re.S).group(1)
    head[idx] = pp + rich(nm) + '</w:p>'
for idx in (4, 5, 6)[len(C.NAMES):]:
    head[idx] = ''
obj_tpl = head[8]
pp = re.search(r'<w:pPr>.*?</w:pPr>', obj_tpl, re.S).group(0)
objs = [f'<w:p>{pp}{rich(o)}</w:p>' for o in C.OBJECTIVES]
head = head[:8] + objs + head[13:]

newdoc = doc[:bstart] + ''.join(head) + ''.join(body) + doc[sect:]
# namespaces needed for OMML / drawing
for ns, uri in [('m', 'http://schemas.openxmlformats.org/officeDocument/2006/math'),
                ('wp', 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'),
                ('r', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships')]:
    if f'xmlns:{ns}=' not in newdoc[:3000]:
        newdoc = newdoc.replace('<w:document ', f'<w:document xmlns:{ns}="{uri}" ', 1)
open(docp, 'w', encoding='utf8').write(newdoc)

anchor = '<w:numIdMacAtCleanup' if '<w:numIdMacAtCleanup' in numx else '</w:numbering>'
numx = numx.replace(anchor, ''.join(new_nums) + anchor, 1)
open(nump, 'w', encoding='utf8').write(numx)
open(relp, 'w', encoding='utf8').write(rels)
if 'Extension="png"' not in cts:
    cts = cts.replace('<Default ', '<Default Extension="png" ContentType="image/png"/><Default ', 1)
open(ctp, 'w', encoding='utf8').write(cts)
print('tables', counters['table'], 'figs', counters['fig'])

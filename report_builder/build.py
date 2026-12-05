# -*- coding: utf-8 -*-
import re, sys, os, shutil
sys.path.insert(0, os.path.dirname(__file__))
from content import OBJECTIVES, DC, ST

TPL = sys.argv[1]      # unpacked template dir
OUT = sys.argv[2]      # output unpacked dir
if os.path.exists(OUT):
    shutil.rmtree(OUT)
shutil.copytree(TPL, OUT)

docp = os.path.join(OUT, 'word', 'document.xml')
nump = os.path.join(OUT, 'word', 'numbering.xml')
doc = open(docp, encoding='utf8').read()
numx = open(nump, encoding='utf8').read()

TEXT_W = 11906 - 1080 - 1080   # 9746 dxa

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

SP0 = '<w:spacing w:after="0" w:line="240" w:lineRule="auto"/>'
SP240 = '<w:spacing w:before="240" w:after="0" w:line="240" w:lineRule="auto"/>'

def P(ppr, runs):
    return f'<w:p><w:pPr>{ppr}</w:pPr>{runs}</w:p>'

# --- numbering instances (restart per list) ---
next_num = [max(map(int, re.findall(r'<w:num w:numId="(\d+)"', numx))) + 1]
new_nums = []
def new_num(abs_id):
    nid = next_num[0]; next_num[0] += 1
    new_nums.append(f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{abs_id}"/>'
                    f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')
    return nid

counters = {'table': 0, 'fig': 0}
body = []

def emit(block):
    k = block[0]
    if k == 'lab':
        pb = '' if block[1].startswith('1.') else '<w:pageBreakBefore/>'
        body.append(P(f'<w:keepNext/>{pb}{SP0}<w:jc w:val="center"/>', rich(block[1], b=True, sz=36)))
    elif k == 'exp':
        body.append(P(f'<w:keepNext/>{SP240}<w:jc w:val="thaiDistribute"/>', rich(block[1], b=True)))
    elif k == 'sec':
        body.append(P(f'<w:keepNext/>{SP240}', rich(block[1], b=True)))
    elif k == 'sub':
        body.append(P(f'<w:keepNext/><w:spacing w:before="120" w:after="0" w:line="240" w:lineRule="auto"/>',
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
            body.append(P('<w:pStyle w:val="ListParagraph"/><w:ind w:left="720" w:hanging="360"/>', rich(it)))
    elif k == 'vars':
        nid = new_num(50)
        for label, items in zip(["ตัวแปรต้น:", "ตัวแปรตาม:", "ตัวแปรควบคุม:"], block[1:]):
            body.append(P(f'<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{nid}"/></w:numPr>'
                          '<w:ind w:left="720" w:hanging="360"/>', rich(label)))
            for it in items:
                body.append(P('<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="49"/></w:numPr>'
                              '<w:ind w:left="1080" w:hanging="360"/>', rich(it)))
    elif k == 'eq':
        body.append(P('<w:spacing w:before="60" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
                      rich(block[1])))
    elif k == 'code':
        lines = block[1].split('\n')
        for n, ln in enumerate(lines):
            before = 60 if n == 0 else 0
            after = 60 if n == len(lines) - 1 else 0
            body.append(P(f'<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
                          f'<w:spacing w:before="{before}" w:after="{after}" w:line="240" w:lineRule="auto"/>'
                          '<w:ind w:left="360" w:right="360"/>',
                          run(ln if ln else ' ', sz=20, font='Consolas') if not has_thai(ln)
                          else ''.join(run(seg, sz=20 if not has_thai(seg) else 26,
                                           font='Consolas' if not has_thai(seg) else None)
                                       for seg in re.split(r'([฀-๿][฀-๿ ]*)', ln) if seg)))
    elif k == 'link':
        body.append(P(SP0, run(block[1])))
    elif k == 'fig':
        counters['fig'] += 1
        body.append(P('<w:keepNext/><w:pBdr><w:top w:val="single" w:sz="4" w:space="4" w:color="A6A6A6"/>'
                      '<w:left w:val="single" w:sz="4" w:space="4" w:color="A6A6A6"/>'
                      '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="A6A6A6"/>'
                      '<w:right w:val="single" w:sz="4" w:space="4" w:color="A6A6A6"/></w:pBdr>'
                      '<w:spacing w:before="240" w:after="0" w:line="240" w:lineRule="auto"/>'
                      '<w:ind w:left="1440" w:right="1440"/><w:jc w:val="center"/>',
                      run('[แทรกภาพ]', color='808080')))
        body.append(P('<w:spacing w:before="60" w:after="120" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>',
                      run(f"ภาพที่ {counters['fig']} ", b=True) + rich(block[1])))
    elif k == 'table':
        counters['table'] += 1
        _, cap, props, rows = block
        tot = sum(props)
        widths = [int(TEXT_W * p / tot) for p in props]
        widths[-1] = TEXT_W - sum(widths[:-1])
        body.append(P('<w:keepNext/><w:spacing w:before="160" w:after="60" w:line="240" w:lineRule="auto"/>',
                      run(f"ตารางที่ {counters['table']} ", b=True) + rich(cap)))
        grid = ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        trs = []
        for ri, row in enumerate(rows):
            tcs = []
            for ci, cell in enumerate(row):
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="E7E6E6"/>' if ri == 0 else ''
                jc = 'center' if (ri == 0 or ci > 0) else 'left'
                tcs.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[ci]}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
                           f'<w:p><w:pPr>{"<w:keepNext/>" if ri < len(rows) - 1 else ""}{SP0}<w:jc w:val="{jc}"/></w:pPr>{rich(cell, b=(ri == 0), sz=28)}</w:p></w:tc>')
            trpr = '<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' if ri == 0 else '<w:trPr><w:cantSplit/></w:trPr>'
            trs.append(f'<w:tr>{trpr}{"".join(tcs)}</w:tr>')
        body.append(f'<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="{TEXT_W}" w:type="dxa"/>'
                    f'<w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
                    f'<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>'
                    f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
                    f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
        body.append(P(SP0, ''))
    else:
        raise ValueError(k)

for b_ in DC + ST:
    emit(b_)

# --- splice into template ---
bstart = doc.index('<w:body>') + len('<w:body>')
sect = doc.index('<w:sectPr')
paras = re.findall(r'<w:p [^>]*?(?:/>|>.*?</w:p>)', doc[bstart:sect], flags=re.S)
head = paras[:14]          # logo/title, Name, Objectives, blank line
# title
head[2] = re.sub(r'(<w:p [^>]*>.*?</w:pPr>).*</w:p>', lambda m: m.group(1) + run('LAB 2: ACTUATORS', b=True) + '</w:p>',
                 head[2], flags=re.S)
# objectives: replace the 5 template bullets (indices 8..12)
obj_tpl = head[8]
pp = re.search(r'<w:pPr>.*?</w:pPr>', obj_tpl, re.S).group(0)
objs = [f'<w:p>{pp}{rich(o)}</w:p>' for o in OBJECTIVES]
head = head[:8] + objs + head[13:]

newdoc = doc[:bstart] + ''.join(head) + ''.join(body) + doc[sect:]
open(docp, 'w', encoding='utf8').write(newdoc)

anchor = '<w:numIdMacAtCleanup' if '<w:numIdMacAtCleanup' in numx else '</w:numbering>'
numx = numx.replace(anchor, ''.join(new_nums) + anchor, 1)
open(nump, 'w', encoding='utf8').write(numx)
print('tables', counters['table'], 'figs', counters['fig'], 'new nums', len(new_nums))

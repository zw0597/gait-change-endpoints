"""Minimal Markdown -> DOCX (headings, bullets, numbered, tables, **bold**, `code`, *italic*)."""
import re, sys
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn

def add_runs(par, text):
    for tok in re.split(r'(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)', text):
        if not tok: continue
        if tok.startswith('**'): r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith('`'): r = par.add_run(tok[1:-1]); r.font.name = 'Consolas'
        elif tok.startswith('*') and len(tok) > 2: r = par.add_run(tok[1:-1]); r.italic = True
        else: par.add_run(tok)

def convert(src, dst):
    doc = Document(); st = doc.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    lines = open(src, encoding='utf-8').read().split('\n'); i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells): rows.append(cells)
                i += 1
            t = doc.add_table(rows=len(rows), cols=max(len(r) for r in rows)); t.style = 'Table Grid'
            for ri, r in enumerate(rows):
                for ci, c in enumerate(r):
                    p = t.cell(ri, ci).paragraphs[0]; add_runs(p, c)
                    if ri == 0:
                        for run in p.runs: run.bold = True
            continue
        m = re.match(r'^(#{1,4})\s+(.*)', l)
        if m: doc.add_heading(m.group(2).replace('**', ''), level=len(m.group(1)))
        elif re.match(r'^\s*[-*]\s+', l):
            lvl = (len(l) - len(l.lstrip())) // 2
            p = doc.add_paragraph(style='List Bullet' if lvl == 0 else 'List Bullet 2'); add_runs(p, re.sub(r'^\s*[-*]\s+', '', l))
        elif re.match(r'^\s*\d+\.\s+', l):
            p = doc.add_paragraph(style='List Number'); add_runs(p, re.sub(r'^\s*\d+\.\s+', '', l))
        elif l.strip() in ('---', '```', ''): pass
        else: add_runs(doc.add_paragraph(), l.strip())
        i += 1
    doc.save(dst)

if __name__ == '__main__':
    convert(sys.argv[1], sys.argv[2])

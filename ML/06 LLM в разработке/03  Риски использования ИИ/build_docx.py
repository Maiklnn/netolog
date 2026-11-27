"""Сборка .docx из Кейсы_утечки_данных_анализ.md (python-docx)."""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

BASE = Path(__file__).resolve().parent
SRC = BASE / "Кейсы_утечки_данных_анализ.md"
DST = BASE / "Кейсы_утечки_данных_анализ.docx"

FONT = "Times New Roman"


def set_font(run, size=None, bold=None, italic=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run._element.rPr.rFonts.set(qn("w:cs"), FONT)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic


def add_rich(par, text, size=12, base_bold=False, base_italic=False):
    """Разбор **жирного** и *курсива*."""
    for chunk in re.split(r"(\*\*.+?\*\*|\*[^*]+?\*)", text):
        if not chunk:
            continue
        bold, italic = base_bold, base_italic
        if chunk.startswith("**") and chunk.endswith("**") and len(chunk) > 4:
            chunk = chunk[2:-2]
            bold = True
        elif chunk.startswith("*") and chunk.endswith("*") and len(chunk) > 2:
            chunk = chunk[1:-1]
            italic = True
        set_font(par.add_run(chunk), size=size, bold=bold, italic=italic)


def style_paragraph(par, space_after=6, space_before=0, first_line=None, line=1.15):
    pf = par.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = line
    if first_line is not None:
        pf.first_line_indent = Cm(first_line)


def heading(doc, text, level):
    sizes = {1: 16, 2: 14, 3: 12.5}
    par = doc.add_paragraph()
    if level == 1:
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_paragraph(par, space_after=10, space_before=0, line=1.0)
    else:
        style_paragraph(par, space_after=8, space_before=14, line=1.0)
    par.paragraph_format.keep_with_next = True
    add_rich(par, text, size=sizes[level], base_bold=True)
    return par


def add_table(doc, rows):
    header, body = rows[0], rows[2:]
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [Cm(3.3), Cm(4.1), Cm(4.6), Cm(5.0)][: len(header)]
    tbl = table._tbl
    tbl_width = sum(w.twips for w in widths)
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(tbl_width))
    for grid_col, w in zip(tbl.tblGrid.findall(qn("w:gridCol")), widths):
        grid_col.set(qn("w:w"), str(w.twips))
    for i, cell_text in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.width = widths[i]
        cell.text = ""
        par = cell.paragraphs[0]
        style_paragraph(par, space_after=2, line=1.0)
        add_rich(par, cell_text, size=10, base_bold=True)
    for row in body:
        cells = table.add_row().cells
        for i, cell_text in enumerate(row):
            cells[i].width = widths[i]
            par = cells[i].paragraphs[0]
            style_paragraph(par, space_after=2, line=1.0)
            add_rich(par, cell_text, size=10)
    doc.add_paragraph()


def build():
    lines = SRC.read_text(encoding="utf-8").splitlines()
    doc = Document()

    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.5)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    doc.core_properties.title = "Кейсы утечки данных: что пошло не так"
    doc.core_properties.subject = "Практическое задание, модуль «Риски использования ИИ»"
    doc.core_properties.language = "ru-RU"

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.strip() == "---":
            i += 1
            continue
        if line.startswith("|"):
            block = []
            while i < n and lines[i].lstrip().startswith("|"):
                block.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            add_table(doc, block)
            continue
        if line.startswith("### "):
            heading(doc, line[4:].strip(), 3)
        elif line.startswith("## "):
            heading(doc, line[3:].strip(), 2)
        elif line.startswith("# "):
            heading(doc, line[2:].strip(), 1)
        elif re.match(r"^\d+\.\s", line):
            par = doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            style_paragraph(par, first_line=0)
            par.paragraph_format.left_indent = Cm(1)
            add_rich(par, line)
        elif line.startswith("- "):
            par = doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            style_paragraph(par, first_line=0)
            par.paragraph_format.left_indent = Cm(1.2)
            add_rich(par, "• " + line[2:])
        else:
            par = doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            style_paragraph(par, first_line=1.25)
            add_rich(par, line.strip())
        i += 1

    doc.save(DST)
    print("сохранено:", DST, DST.stat().st_size, "байт")


if __name__ == "__main__":
    build()

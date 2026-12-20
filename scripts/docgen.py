"""Tiny document model that renders the same content to Markdown and .docx."""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(0x0F, 0x2E, 0x54)
INK = RGBColor(0x11, 0x1A, 0x2B)
SLATE = RGBColor(0x47, 0x55, 0x69)
GRAY = RGBColor(0x64, 0x74, 0x8B)
CELL_ALT = "F4F7FB"


class Doc:
    def __init__(self, part_tag: str):
        self.blocks = []
        self.part_tag = part_tag

    def title(self, text, meta=None):
        self.blocks.append(("title", text))
        if meta:
            self.blocks.append(("meta", meta))
        return self

    def h1(self, text):
        self.blocks.append(("h1", text)); return self

    def h2(self, text):
        self.blocks.append(("h2", text)); return self

    def h3(self, text):
        self.blocks.append(("h3", text)); return self

    def p(self, text):
        self.blocks.append(("p", text)); return self

    def bullets(self, items):
        self.blocks.append(("bullets", items)); return self

    def numbers(self, items):
        self.blocks.append(("numbers", items)); return self

    def table(self, headers, rows, widths=None, font_size=8.5):
        self.blocks.append(("table", {"headers": headers, "rows": rows, "widths": widths, "font_size": font_size})); return self

    def code(self, text):
        self.blocks.append(("code", text)); return self

    def callout(self, text):
        self.blocks.append(("callout", text)); return self

    def image(self, path, width_in=6.4, caption=None):
        self.blocks.append(("image", {"path": str(path), "width": width_in, "caption": caption})); return self

    def pagebreak(self):
        self.blocks.append(("pagebreak", None)); return self

    # ---------------- Markdown ----------------
    def to_markdown(self, base_dir: Path) -> str:
        out = []
        for kind, val in self.blocks:
            if kind == "title":
                out.append(f"# {val}\n")
            elif kind == "meta":
                out.append(f"*{val}*\n")
            elif kind == "h1":
                out.append(f"\n## {val}\n")
            elif kind == "h2":
                out.append(f"\n### {val}\n")
            elif kind == "h3":
                out.append(f"\n#### {val}\n")
            elif kind == "p":
                out.append(f"{val}\n")
            elif kind == "bullets":
                out.append("\n".join(f"- {it}" for it in val) + "\n")
            elif kind == "numbers":
                out.append("\n".join(f"{i}. {it}" for i, it in enumerate(val, 1)) + "\n")
            elif kind == "table":
                hdr = val["headers"]
                out.append("| " + " | ".join(str(h).replace("|", "\\|") for h in hdr) + " |")
                out.append("| " + " | ".join("---" for _ in hdr) + " |")
                for row in val["rows"]:
                    out.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", "<br>") for c in row) + " |")
                out.append("")
            elif kind == "code":
                out.append("```sql\n" + val.rstrip() + "\n```\n")
            elif kind == "callout":
                out.append("> " + val.replace("\n", "\n> ") + "\n")
            elif kind == "image":
                try:
                    rel = Path(val["path"]).resolve().relative_to(base_dir.resolve()).as_posix()
                except ValueError:
                    rel = Path(val["path"]).as_posix()
                cap = val.get("caption") or ""
                out.append(f"![{cap}]({rel})\n" + (f"*{cap}*\n" if cap else ""))
            elif kind == "pagebreak":
                out.append("\n---\n")
        return "\n".join(out)

    # ---------------- DOCX ----------------
    def to_docx(self, path: Path, footer_text: str):
        doc = Document()
        sec = doc.sections[0]
        sec.top_margin = Inches(0.8)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.9)
        sec.right_margin = Inches(0.9)

        normal = doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        normal.paragraph_format.space_after = Pt(5)
        normal.paragraph_format.line_spacing = 1.12

        # header
        hp = sec.header.paragraphs[0]
        hp.text = "ITT117 Introduction to Data Science and Programming  |  Final Project Portfolio  |  University of the Commonwealth Caribbean"
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for r in hp.runs:
            r.font.size = Pt(7.5)
            r.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        # footer with page number field
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = fp.add_run(footer_text + "   |   Page ")
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        _add_page_field(fp)

        usable = 6.7  # inches (Letter 8.5 - 1.8 margins)
        for kind, val in self.blocks:
            if kind == "title":
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(2)
                r = p.add_run(val)
                r.font.size = Pt(21)
                r.font.bold = True
                r.font.color.rgb = INK
            elif kind == "meta":
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(10)
                _bottom_border(p, "D6E0EC", 8)
                _add_inline(p, val, size=9.5, color=GRAY, italic_all=True)
            elif kind in ("h1", "h2", "h3"):
                sizes = {"h1": 14.5, "h2": 12, "h3": 10.8}
                before = {"h1": 14, "h2": 10, "h3": 8}
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(before[kind])
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
                r = p.add_run(val)
                r.font.size = Pt(sizes[kind])
                r.font.bold = True
                r.font.color.rgb = NAVY
                if kind == "h1":
                    _bottom_border(p, "E3ECF8", 6)
            elif kind == "p":
                p = doc.add_paragraph()
                _add_inline(p, val)
            elif kind == "bullets":
                for it in val:
                    p = doc.add_paragraph(style="List Bullet")
                    p.paragraph_format.space_after = Pt(2.5)
                    _add_inline(p, it)
            elif kind == "numbers":
                for i, it in enumerate(val, 1):
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.28)
                    p.paragraph_format.first_line_indent = Inches(-0.22)
                    p.paragraph_format.space_after = Pt(3)
                    r = p.add_run(f"{i}.  ")
                    r.font.bold = True
                    r.font.color.rgb = NAVY
                    _add_inline(p, it)
            elif kind == "table":
                self._add_table(doc, val, usable)
            elif kind == "code":
                tbl = doc.add_table(rows=1, cols=1)
                tbl.style = "Table Grid"
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                cell = tbl.cell(0, 0)
                _shade_cell(cell, "F4F7FB")
                _cell_margins(cell, 90, 90, 60, 60)
                lines = val.rstrip("\n").split("\n")
                for i, line in enumerate(lines):
                    para = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
                    para.paragraph_format.space_after = Pt(0)
                    para.paragraph_format.space_before = Pt(0)
                    para.paragraph_format.line_spacing = 1.0
                    r = para.add_run(line if line else " ")
                    r.font.name = "Consolas"
                    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
                    r.font.size = Pt(8)
                    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
                _set_table_borders(tbl, "D9E2EC")
                _no_split(tbl.rows[0])
                sp = doc.add_paragraph()
                sp.paragraph_format.space_before = Pt(0)
                sp.paragraph_format.space_after = Pt(2)
                sp.paragraph_format.line_spacing = Pt(2)
            elif kind == "callout":
                tbl = doc.add_table(rows=1, cols=1)
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                cell = tbl.cell(0, 0)
                _shade_cell(cell, "EEF4FB")
                _cell_margins(cell, 140, 140, 90, 90)
                _set_table_borders(tbl, "B9D3EC")
                _no_split(tbl.rows[0])
                para = cell.paragraphs[0]
                para.paragraph_format.space_after = Pt(0)
                _add_inline(para, val, size=10)
                sp = doc.add_paragraph()
                sp.paragraph_format.space_before = Pt(0)
                sp.paragraph_format.space_after = Pt(2)
                sp.paragraph_format.line_spacing = Pt(2)
            elif kind == "image":
                p = doc.add_picture(val["path"], width=Inches(min(val["width"], usable)))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                if val.get("caption"):
                    cp = doc.add_paragraph()
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    cr = cp.add_run(val["caption"])
                    cr.font.size = Pt(8.5)
                    cr.font.italic = True
                    cr.font.color.rgb = GRAY
            elif kind == "pagebreak":
                doc.add_page_break()

        # document core properties
        doc.core_properties.author = "Turay Shippy"
        doc.core_properties.subject = f"ITT117 Final Project - {self.part_tag}"
        doc.core_properties.title = self.part_tag
        path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(path))

    def _add_table(self, doc, spec, usable):
        headers, rows, widths, fs = spec["headers"], spec["rows"], spec["widths"], spec.get("font_size", 8.5)
        tbl = doc.add_table(rows=1, cols=len(headers))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        if not widths:
            widths = [usable / len(headers)] * len(headers)
        else:
            total = sum(widths)
            widths = [w / total * usable for w in widths]
        hdr_cells = tbl.rows[0].cells
        for i, h in enumerate(headers):
            cell = hdr_cells[i]
            _shade_cell(cell, "0F2E54")
            _cell_margins(cell, 70, 70, 45, 45)
            para = cell.paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            r = para.add_run(str(h))
            r.font.size = Pt(fs)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _mark_header_row(tbl.rows[0])
        _no_split(tbl.rows[0])
        for ri, row in enumerate(rows):
            cells = tbl.add_row().cells
            _no_split(tbl.rows[-1])
            for ci, val in enumerate(row):
                cell = cells[ci]
                _cell_margins(cell, 70, 70, 40, 40)
                if ri % 2 == 1:
                    _shade_cell(cell, CELL_ALT)
                para = cell.paragraphs[0]
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = 1.05
                _add_inline(para, str(val), size=fs)
        for row in tbl.rows:
            for i, cell in enumerate(row.cells):
                cell.width = Inches(widths[i])
        _set_table_borders(tbl, "D5DEE8")
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(3)
        sp.paragraph_format.line_spacing = Pt(2)

    def save(self, md_path: Path, docx_path: Path | None = None, footer_text: str | None = None):
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(self.to_markdown(md_path.parent), encoding="utf-8")
        if docx_path is not None:
            self.to_docx(docx_path, footer_text or self.part_tag)
        return md_path


INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def _add_inline(para, text, size=None, color=None, bold_all=False, italic_all=False):
    for tok in INLINE_RE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            inner = tok[2:-2]
            if inner.startswith("`") and inner.endswith("`") and len(inner) > 2:
                r = para.add_run(inner[1:-1])
                r.font.name = "Consolas"
                r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
                r.font.size = Pt((size or 10.5) - 1.0)
                r.font.bold = True
                r.font.color.rgb = color if color is not None else RGBColor(0x0F, 0x2E, 0x54)
                if italic_all:
                    r.font.italic = True
                continue
            r = para.add_run(inner)
            r.font.bold = True
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
            if italic_all:
                r.font.italic = True
            continue
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            r = para.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            r.font.size = Pt((size or 10.5) - 1.0)
            r.font.color.rgb = RGBColor(0x0F, 0x2E, 0x54)
            if bold_all:
                r.font.bold = True
            if italic_all:
                r.font.italic = True
            continue
        else:
            r = para.add_run(tok)
            if bold_all:
                r.font.bold = True
        if size:
            r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
        if italic_all:
            r.font.italic = True


def _shade_cell(cell, hex_fill):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def _cell_margins(cell, top, bottom, left, right):
    tcPr = cell._element.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("bottom", bottom), ("start", left), ("end", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


def _set_table_borders(tbl, color):
    tblPr = tbl._element.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def _mark_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def _no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def _bottom_border(paragraph, color, size):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def _add_page_field(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

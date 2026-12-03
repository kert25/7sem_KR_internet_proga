"""DOCX primitives for the explanatory note.

The formatting follows the department guide: A4, margins 30/15/20/20 mm, Times New
Roman 14 pt, exact 21 pt line spacing, justified text, 12.5 mm first-line indent and
page numbers centred at the bottom from the table of contents on.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"
MONO = "Courier New"
BODY_SIZE = Pt(14)
LINE_SPACING = Pt(21)
INDENT = Cm(1.25)


def _set_run_font(run, name: str = FONT, size: Pt | None = None, bold: bool | None = None) -> None:
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run._element.rPr.rFonts.set(qn("w:cs"), name)
    if size is not None:
        run.font.size = size
    if bold is not None:
        run.font.bold = bold


def _set_style_font(style, name: str, size: Pt, bold: bool) -> None:
    style.font.name = name
    style.font.size = size
    style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    # Тематические шрифты шаблона (majorHAnsi и т. п.) приоритетнее явного
    # w:ascii, поэтому у стиля заголовка их нужно снять, иначе Word рисует
    # заголовки Calibri вместо Times New Roman.
    for attribute in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(attribute)) is not None:
            del rfonts.attrib[qn(attribute)]
    for attribute in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attribute), name)


def _add_field(paragraph, instruction: str) -> None:
    """Insert a Word field (for example PAGE or TOC) into a paragraph."""

    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction_text = OxmlElement("w:instrText")
    instruction_text.set(qn("xml:space"), "preserve")
    instruction_text.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instruction_text)
    run._r.append(separate)
    run._r.append(end)


class Report:
    """Builder that keeps paragraph, figure and table numbering consistent."""

    def __init__(self, images_dir: Path) -> None:
        self.images_dir = images_dir
        self.doc = Document()
        self.figure_number = 0
        self.table_number = 0
        self._heading_count = 0
        self._setup_section()
        self._setup_styles()
        self._setup_footer()

    # -- document setup -----------------------------------------------------

    def _setup_section(self) -> None:
        section = self.doc.sections[0]
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        # Титул и бланк задания идут без колонтитула: нумерация начинается с содержания.
        section.different_first_page_header_footer = False

    def _setup_styles(self) -> None:
        normal = self.doc.styles["Normal"]
        _set_style_font(normal, FONT, BODY_SIZE, False)
        paragraph = normal.paragraph_format
        paragraph.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        paragraph.line_spacing = LINE_SPACING
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        paragraph.first_line_indent = INDENT
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        for name, size in (("Heading 1", Pt(14)), ("Heading 2", Pt(14))):
            style = self.doc.styles[name]
            _set_style_font(style, FONT, size, True)
            style.font.color.rgb = RGBColor(0, 0, 0)
            fmt = style.paragraph_format
            fmt.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            fmt.line_spacing = LINE_SPACING
            fmt.space_before = Pt(14)
            fmt.space_after = Pt(14)
            fmt.first_line_indent = INDENT
            fmt.keep_with_next = True

        self._setup_toc_styles()

    def _setup_toc_styles(self) -> None:
        """Define compact TOC styles so the field fits on one page."""

        from docx.enum.style import WD_STYLE_TYPE

        for name in ("TOC 1", "TOC 2"):
            if name in [style.name for style in self.doc.styles]:
                style = self.doc.styles[name]
            else:
                style = self.doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
                style.base_style = self.doc.styles["Normal"]
            _set_style_font(style, FONT, Pt(12), False)
            fmt = style.paragraph_format
            fmt.first_line_indent = Cm(0)
            fmt.line_spacing_rule = WD_LINE_SPACING.SINGLE
            fmt.space_after = Pt(3)
            fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def _setup_footer(self) -> None:
        """Титул и бланк задания — без номера страницы."""

        footer = self.doc.sections[0].footer
        footer.is_linked_to_previous = False
        for paragraph in footer.paragraphs:
            for run in list(paragraph.runs):
                run._r.getparent().remove(run._r)

    def begin_page_numbering(self) -> None:
        """Новая секция с содержания: номер по центру, нумерация сквозная."""

        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        section.different_first_page_header_footer = False
        footer = section.footer
        footer.is_linked_to_previous = False
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        _add_field(paragraph, " PAGE ")
        for run in paragraph.runs:
            _set_run_font(run, FONT, Pt(12), False)

    # -- blocks -------------------------------------------------------------

    def p(
        self,
        text: str = "",
        *,
        bold: bool = False,
        italic: bool = False,
        align: str = "justify",
        indent: bool = True,
        size: Pt = BODY_SIZE,
        space_before: Pt = Pt(0),
        space_after: Pt = Pt(0),
    ):
        paragraph = self.doc.add_paragraph()
        paragraph.style = self.doc.styles["Normal"]
        paragraph.paragraph_format.first_line_indent = INDENT if indent else Cm(0)
        paragraph.paragraph_format.space_before = space_before
        paragraph.paragraph_format.space_after = space_after
        paragraph.alignment = {
            "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
            "left": WD_ALIGN_PARAGRAPH.LEFT,
            "center": WD_ALIGN_PARAGRAPH.CENTER,
            "right": WD_ALIGN_PARAGRAPH.RIGHT,
        }[align]
        run = paragraph.add_run(text)
        _set_run_font(run, FONT, size, bold)
        run.font.italic = italic
        return paragraph

    def h1(self, text: str) -> None:
        paragraph = self.doc.add_paragraph(style="Heading 1")
        if self._heading_count > 0:
            paragraph.paragraph_format.page_break_before = True
        self._heading_count += 1
        paragraph.add_run(text.upper())

    def h2(self, text: str) -> None:
        paragraph = self.doc.add_paragraph(style="Heading 2")
        paragraph.add_run(text)

    def bullets(self, items: list[str], marker: str = "–") -> None:
        for item in items:
            paragraph = self.doc.add_paragraph()
            paragraph.paragraph_format.first_line_indent = INDENT
            paragraph.paragraph_format.left_indent = Cm(1.25)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = paragraph.add_run(f"{marker} {item}")
            _set_run_font(run, FONT, BODY_SIZE, False)

    def numbered(self, items: list[str]) -> None:
        for index, item in enumerate(items, start=1):
            paragraph = self.doc.add_paragraph()
            paragraph.paragraph_format.first_line_indent = INDENT
            paragraph.paragraph_format.left_indent = Cm(1.25)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = paragraph.add_run(f"{index}. {item}")
            _set_run_font(run, FONT, BODY_SIZE, False)

    def table_caption(self, caption: str) -> None:
        self.table_number += 1
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.space_before = Pt(12)
        paragraph.paragraph_format.keep_with_next = True
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = paragraph.add_run(f"Таблица {self.table_number} – {caption}")
        _set_run_font(run, FONT, Pt(12), False)

    def table(self, caption: str, headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> None:
        self.table_caption(caption)
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True

        header_cells = table.rows[0].cells
        for index, header in enumerate(headers):
            header_cells[index].text = ""
            paragraph = header_cells[index].paragraphs[0]
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(header)
            _set_run_font(run, FONT, Pt(12), True)

        header_properties = table.rows[0]._tr.get_or_add_trPr()
        repeat_header = OxmlElement("w:tblHeader")
        repeat_header.set(qn("w:val"), "true")
        header_properties.append(repeat_header)

        for row_data in rows:
            cells = table.add_row().cells
            for index, value in enumerate(row_data):
                cells[index].text = ""
                paragraph = cells[index].paragraphs[0]
                paragraph.paragraph_format.first_line_indent = Cm(0)
                paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                run = paragraph.add_run(value)
                _set_run_font(run, FONT, Pt(12), False)

        # Keep rows intact and pull the whole table onto one page when possible.
        for row_index, row in enumerate(table.rows):
            row_properties = row._tr.get_or_add_trPr()
            no_split = OxmlElement("w:cantSplit")
            no_split.set(qn("w:val"), "true")
            row_properties.append(no_split)
            if row_index < len(table.rows) - 1:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.keep_with_next = True

        if widths is not None:
            for row in table.rows:
                for index, width in enumerate(widths):
                    row.cells[index].width = Cm(width)

        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.first_line_indent = Cm(0)
        spacer.paragraph_format.line_spacing = Pt(6)

    def figure(self, filename: str, caption: str, width_cm: float = 16.0) -> None:
        self.figure_number += 1
        source = self.images_dir / filename
        if not source.exists():
            source = self.images_dir.parent / "screenshots" / filename
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        run.add_picture(str(source), width=Cm(width_cm))

        caption_paragraph = self.doc.add_paragraph()
        caption_paragraph.paragraph_format.first_line_indent = Cm(0)
        caption_paragraph.paragraph_format.space_after = Pt(12)
        caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption_run = caption_paragraph.add_run(f"Рисунок {self.figure_number} – {caption}")
        _set_run_font(caption_run, FONT, Pt(12), False)

    def code(self, text: str, *, size: Pt = Pt(10), indent: bool = True) -> None:
        """Insert a monospaced fragment with light shading."""

        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.left_indent = Cm(1.25 if indent else 0)
        paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

        properties = OxmlElement("w:pPr")
        shading = OxmlElement("w:shd")
        shading.set(qn("w:val"), "clear")
        shading.set(qn("w:color"), "auto")
        shading.set(qn("w:fill"), "F4F6FA")
        properties.append(shading)
        paragraph._p.insert(0, properties)

        for index, line in enumerate(text.rstrip("\n").split("\n")):
            run = paragraph.add_run(line)
            _set_run_font(run, MONO, size, False)
            if index < len(text.rstrip("\n").split("\n")) - 1:
                run.add_break()

    def page_break(self) -> None:
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def toc(self) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        _add_field(paragraph, 'TOC \\o "1-2" \\h \\z \\u')

    def formula(self, expression: str, number: int) -> None:
        """Centered formula with its number at the right margin."""

        from docx.enum.text import WD_TAB_ALIGNMENT

        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(8.25), WD_TAB_ALIGNMENT.CENTER)
        paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(17.0), WD_TAB_ALIGNMENT.RIGHT)
        run = paragraph.add_run(f"\t{expression}\t({number})")
        _set_run_font(run, FONT, BODY_SIZE, False)

    def save(self, path: Path) -> None:
        self.doc.save(path)

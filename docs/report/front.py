"""Title page and assignment sheet — по приложениям 1 и 2 методички.

Формы воспроизводятся как в методичке: те же строки, те же подписи под ними,
тема на своей линии над «ПОЯСНИТЕЛЬНАЯ ЗАПИСКА». Значения (студент, группа,
руководитель, вариант, тема) берутся из `_course.json`; поля, которых там нет,
остаются пустыми линиями формы.
"""

from __future__ import annotations

import json
from pathlib import Path

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from docs.report.docx_kit import FONT, Report

CONFIG = Path(__file__).resolve().parents[2] / "_course.json"

# Значения титульника и бланка задания — только из _course.json: константы в
# генераторе расходятся с конфигом незаметно, и гейт ловит это уже на сдаче.
# Константы ниже — аварийный запас на случай сборки без конфига.
FALLBACK = {
    "theme": (
        "Разработка системы автоматического доказательства корректности алгоритмов "
        "на основе интерактивного theorem proving"
    ),
    "student": "К. Лаукерт",
    "group": "220032-11",
    "teacher": "",
    "teacher_title": "",
    "variant": "",
    "city": "Тула",
    "year": "2026",
}


def _context() -> dict:
    """Прочитать контекст из _course.json; без файла — аварийные значения."""

    try:
        payload = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return dict(FALLBACK)
    values = {}
    for key in FALLBACK:
        value = payload.get(key)
        values[key] = str(value).strip() if isinstance(value, str) and value.strip() else ""
    return values


_CONTEXT = _context()
TITLE = _CONTEXT["theme"]
STUDENT = _CONTEXT["student"]
GROUP = _CONTEXT["group"]
TEACHER = _CONTEXT["teacher"]
TEACHER_TITLE = _CONTEXT["teacher_title"]
VARIANT = str(_CONTEXT["variant"])
CITY = _CONTEXT["city"]
YEAR = str(_CONTEXT["year"])

# Ширина полосы набора: A4 минус поля 30/15 мм.
TEXT_WIDTH_CM = 16.0


def _run(paragraph, text: str, *, size: Pt = Pt(14), bold: bool = False, caps: bool = False):
    run = paragraph.add_run(text.upper() if caps else text)
    run.font.name = FONT
    run.font.size = size
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run._element.rPr.rFonts.set(qn("w:cs"), FONT)
    return run


def _line(report: Report, text: str, *, size: Pt = Pt(14), bold: bool = False,
          caps: bool = False, align=WD_ALIGN_PARAGRAPH.CENTER) -> None:
    paragraph = report.doc.add_paragraph()
    paragraph.style = report.doc.styles["Normal"]
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = Pt(21)
    paragraph.alignment = align
    if text:
        _run(paragraph, text, size=size, bold=bold, caps=caps)


def _gap(report: Report, count: int = 1) -> None:
    for _ in range(count):
        _line(report, "")


def _bottom_border(cell) -> None:
    """Линия формы — нижняя граница ячейки, а не подчёркивание после текста."""

    cell_properties = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    for name, value in (("w:val", "single"), ("w:sz", "6"), ("w:space", "0"),
                        ("w:color", "000000")):
        bottom.set(qn(name), value)
    borders.append(bottom)
    cell_properties.append(borders)


def _cell_text(cell, text: str, *, size: Pt = Pt(14), bold: bool = False,
               align=WD_ALIGN_PARAGRAPH.CENTER, spacing: Pt = Pt(16)) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = spacing
    paragraph.alignment = align
    if text:
        _run(paragraph, text, size=size, bold=bold)


def _field_table(report: Report, label: str, values: list[str], captions: list[str],
                 widths: list[float]) -> None:
    """Строка формы: подпись слева, три поля с линиями, подписи полей под ними."""

    table = report.doc.add_table(rows=2, cols=len(values) + 1)
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    label_cell = table.cell(0, 0)
    _cell_text(label_cell, label, align=WD_ALIGN_PARAGRAPH.LEFT)
    for index, value in enumerate(values, start=1):
        cell = table.cell(0, index)
        _cell_text(cell, value)
        _bottom_border(cell)

    _cell_text(table.cell(1, 0), "")
    for index, caption in enumerate(captions, start=1):
        _cell_text(table.cell(1, index), caption, size=Pt(7), spacing=Pt(9))

    for row in table.rows:
        row.cells[0].width = Cm(widths[0])
        for index, width in enumerate(widths[1:], start=1):
            row.cells[index].width = Cm(width)


def _theme_block(report: Report) -> None:
    """Тема на линии формы с подписью «(тема курсовой работы)»."""

    table = report.doc.add_table(rows=2, cols=1)
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    top = table.cell(0, 0)
    _cell_text(top, TITLE, bold=True)
    top.paragraphs[0].paragraph_format.line_spacing = Pt(18)
    _bottom_border(top)
    top.width = Cm(TEXT_WIDTH_CM)

    caption = table.cell(1, 0)
    _cell_text(caption, "(тема курсовой работы)", size=Pt(8))
    caption.width = Cm(TEXT_WIDTH_CM)


def title_page(report: Report) -> None:
    """Титульный лист по приложению 2 методички."""

    _line(report, "МИНОБРНАУКИ РОССИИ", bold=True, caps=True)
    _line(report, "Федеральное государственное бюджетное образовательное", bold=True, caps=True)
    _line(report, "учреждение высшего образования", bold=True, caps=True)
    _line(report, "«Тульский государственный университет»", bold=True, caps=True)
    _gap(report)
    _line(report, "Институт прикладной математики и компьютерных наук")
    _line(report, "Кафедра «Информационная безопасность»")
    _gap(report, 2)

    _theme_block(report)
    _gap(report, 2)

    _line(report, "ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", bold=True, size=Pt(16))
    _line(report, "к курсовой работе")
    _line(report, "по дисциплине «ИНТЕРНЕТ-ПРОГРАММИРОВАНИЕ»", bold=True)
    _gap(report, 3)

    _field_table(
        report,
        "Студент гр.",
        [GROUP, "", STUDENT],
        ["(индекс группы)", "(подпись и дата)", "(инициалы и фамилия)"],
        [3.4, 3.8, 3.4, 4.6],
    )
    _gap(report)
    _field_table(
        report,
        "Руководитель",
        [TEACHER_TITLE, "", TEACHER],
        ["(должность и ученая степень)", "(подпись и дата)", "(инициалы и фамилия)"],
        [3.4, 3.8, 3.4, 4.6],
    )

    _gap(report, 2)
    _line(report, f"{CITY.upper()} {YEAR}".rstrip())
    report.page_break()


def _form_line(report: Report, text: str) -> None:
    _line(report, text, align=WD_ALIGN_PARAGRAPH.LEFT)


def task_page(report: Report) -> None:
    """Бланк задания по приложению 1 методички — те же строки и подписи."""

    _line(report, "ЗАДАНИЕ", bold=True, size=Pt(16))
    _line(report, "на курсовую работу по дисциплине «Интернет-программирование»")
    _gap(report)
    _form_line(report, f"студента гр. {GROUP} {STUDENT}".rstrip())
    _gap(report)
    _form_line(report, f"ТЕМА: {TITLE}".rstrip())
    _gap(report)
    data = "Исходные данные: методические указания по выполнению курсовой работы"
    if VARIANT:
        data += f"; индивидуальный вариант № {VARIANT}"
    data += ("; инструмент интерактивного доказательства теорем Lean 4; "
             "документация Lean, FastAPI, SQLAlchemy, React.")
    _form_line(report, data)
    _gap(report, 2)
    for line in (
        "Задание получил:______________________________________________",
        "Дата выдачи задания :__________________________________________",
        "Задание выдал:________________________________________________",
        "Срок защиты курсовой работы: __________________________________",
        "Замечания консультанта: _______________________________________",
        "_____________________________________________________________",
        "_____________________________________________________________",
        "К защите допущен. Консультант работы __________________________",
        '"___"______________20__г.',
    ):
        _form_line(report, line)

    report.page_break()


def contents_page(report: Report) -> None:
    """Содержание: с этой страницы начинается нумерация, поле TOC заполнит Word."""

    report.begin_page_numbering()
    _line(report, "Содержание", bold=True)
    _gap(report)
    report.toc()
    report.page_break()
